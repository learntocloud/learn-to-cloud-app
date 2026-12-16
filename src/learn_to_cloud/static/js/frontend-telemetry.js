(function () {
    'use strict';

    var telemetry = window.appInsights;
    if (!telemetry) {
        return;
    }

    function cleanUrl(value) {
        var url = new URL(value, window.location.origin);
        url.username = '';
        url.password = '';
        url.search = '';
        url.hash = '';
        return url.href;
    }

    telemetry.addTelemetryInitializer(function (envelope) {
        var data = envelope.baseData;
        if (data) {
            ['uri', 'url', 'refUri'].forEach(function (key) {
                if (data[key]) {
                    data[key] = cleanUrl(data[key]);
                }
            });
            if (envelope.baseType === 'RemoteDependencyData') {
                data.target = cleanUrl(data.target);
                data.name = data.name.split(/[?#]/, 1)[0];
            }
            if (envelope.baseType === 'ExceptionData') {
                // The SDK merges both sources into the exported properties.
                [data.properties, envelope.data].forEach(function (properties) {
                    if (properties) {
                        if (properties.url) {
                            properties.url = cleanUrl(properties.url);
                        }
                        delete properties.errorSrc;
                    }
                });
            }
        }
        return true;
    });
    telemetry.loadAppInsights();
    telemetry.trackPageView();

    // Reading time counts only while the tab is visible and the reader has
    // interacted within the idle window. The read ID covers one page view.
    var READ_IDLE_MS = 60000;
    var READ_MAX_MS = 30 * 60 * 1000;
    var read = null;

    function newReadId() {
        if (window.crypto && window.crypto.randomUUID) {
            return window.crypto.randomUUID();
        }
        return Math.random().toString(36).slice(2) + Date.now().toString(36);
    }

    function isVisible() {
        return document.visibilityState !== 'hidden';
    }

    function updateDepth() {
        var main = document.querySelector('main');
        if (!read || !main) {
            return;
        }
        var rect = main.getBoundingClientRect();
        if (rect.height <= 0) {
            return;
        }
        var seen = (window.innerHeight - rect.top) / rect.height;
        var depth = Math.max(0, Math.min(100, Math.floor(seen * 4) * 25));
        read.depth = Math.max(read.depth, depth);
    }

    function startRead() {
        var now = Date.now();
        read = {
            id: newReadId(),
            page: document.title || '',
            activeMs: 0,
            sentMs: 0,
            since: isVisible() ? now : null,
            lastInput: now,
            depth: 0
        };
        updateDepth();
    }

    function pauseRead(now) {
        if (read.since !== null) {
            var until = Math.min(now, read.lastInput + READ_IDLE_MS);
            read.activeMs += Math.max(until - read.since, 0);
            read.since = null;
        }
    }

    function noteInput() {
        if (!read || !isVisible()) {
            return;
        }
        var now = Date.now();
        if (read.since !== null && now - read.lastInput > READ_IDLE_MS) {
            pauseRead(now);
        }
        if (read.since === null) {
            read.since = now;
        }
        read.lastInput = now;
    }

    function sendRead() {
        if (!read) {
            return false;
        }
        pauseRead(Date.now());
        var seconds = Math.floor(
            (Math.min(read.activeMs, READ_MAX_MS) - read.sentMs) / 1000
        );
        if (seconds < 1) {
            return false;
        }
        read.sentMs += seconds * 1000;
        telemetry.trackEvent({ name: 'page.read' }, {
            page: read.page,
            readId: read.id,
            activeSeconds: String(seconds),
            scrollDepth: String(read.depth)
        });
        return true;
    }

    function sendReadBeforeUnload() {
        if (sendRead()) {
            telemetry.onunloadFlush();
        }
    }

    function nextPage() {
        sendRead();
        startRead();
        telemetry.trackPageView();
    }

    startRead();
    ['wheel', 'keydown', 'pointerdown', 'pointermove', 'touchstart'].forEach(
        function (name) {
            document.addEventListener(name, noteInput, { passive: true });
        }
    );
    document.addEventListener('scroll', function () {
        noteInput();
        updateDepth();
    }, { passive: true });
    document.addEventListener('visibilitychange', function () {
        if (!isVisible()) {
            sendReadBeforeUnload();
        } else if (read) {
            read.since = Date.now();
            read.lastInput = read.since;
        }
    });
    window.addEventListener('pagehide', sendReadBeforeUnload);

    function eventProperties(element) {
        return {
            phase: element.dataset.telemetryPhase || '',
            nextPhase: element.dataset.telemetryNextPhase || '',
            phaseOptional: element.dataset.telemetryPhaseOptional || '',
            nextPhaseOptional: element.dataset.telemetryNextPhaseOptional || '',
            transitionId: element.dataset.telemetryTransitionId || ''
        };
    }

    function trackViewEvents(root) {
        if (!root || !root.querySelectorAll) {
            return;
        }
        root.querySelectorAll('[data-telemetry-view-event]').forEach(function (element) {
            if (element.dataset.telemetryTracked === 'true') {
                return;
            }
            element.dataset.telemetryTracked = 'true';
            telemetry.trackEvent(
                { name: element.dataset.telemetryViewEvent },
                eventProperties(element)
            );
        });
    }

    document.addEventListener('DOMContentLoaded', function () {
        trackViewEvents(document);
    });
    document.addEventListener('click', function (event) {
        if (!event.target || !event.target.closest) {
            return;
        }
        var element = event.target.closest('[data-telemetry-event]');
        if (!element) {
            return;
        }
        telemetry.trackEvent(
            { name: element.dataset.telemetryEvent },
            eventProperties(element)
        );
    });

    // SDK history tracking counts HTMX's replaceState + pushState twice.
    document.addEventListener('htmx:afterSettle', function (event) {
        if (event.detail && event.detail.boosted) {
            nextPage();
            trackViewEvents(event.detail.elt || document);
        }
    });
    document.addEventListener('htmx:historyRestore', nextPage);
})();
