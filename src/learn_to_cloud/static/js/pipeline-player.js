/**
 * Pipeline diagram player: morphs tabular stage data in a single canvas.
 *
 * Instead of highlighting one card at a time, the player builds a workbench
 * panel from the diagram's chip data and animates the data itself between
 * stages: reordering rows slide into place (FLIP), dropped chips fade out,
 * added chips pop in, and merged rows collapse. The static card grid hides
 * while the tour runs and returns on Reset.
 *
 * Progressive enhancement: without JavaScript the grid stays fully visible.
 * ``pairRows`` is a pure function exported for the Node test harness
 * (tests/rendering/pipeline_player_frontend.cjs).
 */
(function () {
    "use strict";

    const STAGE_MS = 1200;
    const MORPH_MS = 450;
    const ROW_STAGGER_MS = 45;

    /* ---------- pure helpers ---------- */

    function rowMap(row) {
        const map = {};
        for (const cell of row) map[cell.col] = cell.value;
        return map;
    }

    function pairScore(oldRow, newRow) {
        const oldMap = rowMap(oldRow);
        let matches = 0;
        let shared = 0;
        for (const cell of newRow) {
            if (cell.col in oldMap) {
                shared += 1;
                if (oldMap[cell.col] === cell.value) matches += 1;
            }
        }
        return matches * 2 + shared;
    }

    /**
     * Greedily pair old-stage rows with new-stage rows by shared-column
     * value matches (best score wins, ties keep source order). Returns the
     * pair list (oldIndex -1 = animate in) and collapsed old-row indexes.
     */
    function pairRows(oldRows, newRowRows) {
        const used = new Set();
        const pairs = [];
        for (let i = 0; i < newRowRows.length; i += 1) {
            let best = -1;
            let bestScore = 0;
            for (let j = 0; j < oldRows.length; j += 1) {
                if (used.has(j)) continue;
                const score = pairScore(oldRows[j], newRowRows[i]);
                if (score > bestScore) {
                    bestScore = score;
                    best = j;
                }
            }
            if (best >= 0) used.add(best);
            pairs.push({ oldIndex: best, newIndex: i });
        }
        const collapsed = [];
        for (let j = 0; j < oldRows.length; j += 1) {
            if (!used.has(j)) collapsed.push(j);
        }
        return { pairs, collapsed };
    }

    if (typeof module !== "undefined" && module.exports) {
        module.exports = { pairRows, pairScore };
        return;
    }

    /* ---------- DOM player ---------- */

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

    function chipSlug(column) {
        return (
            column
                .toLowerCase()
                .replace(/[^a-z0-9]+/g, "-")
                .replace(/^-|-$/g, "") || "chip"
        );
    }

    function buildChip(column, value) {
        const chip = document.createElement("span");
        chip.className = `pipeline-chip chip-${chipSlug(column)}`;
        chip.dataset.col = column;
        chip.textContent = value;
        return chip;
    }

    function buildRow(row) {
        const rowEl = document.createElement("div");
        rowEl.className = "pipeline-row";
        for (const cell of row) rowEl.appendChild(buildChip(cell.col, cell.value));
        return rowEl;
    }

    function rowFromElement(rowEl) {
        return Array.from(rowEl.querySelectorAll(".pipeline-chip")).map((chip) => ({
            col: chip.dataset.col,
            value: chip.textContent,
        }));
    }

    function readStages(figure) {
        return Array.from(figure.querySelectorAll(".pipeline-step")).map((step) => {
            const labelEl = step.querySelector(".pipeline-label");
            const noteEl = step.querySelector(".pipeline-note");
            return {
                label: labelEl ? labelEl.textContent : "",
                note: noteEl ? noteEl.textContent : "",
                rows: Array.from(step.querySelectorAll(".pipeline-row")).map(
                    rowFromElement,
                ),
            };
        });
    }

    function initFigure(figure) {
        const grid = figure.querySelector("ol");
        const stages = readStages(figure);
        if (!grid || stages.length < 2) return;
        if (stages.some((stage) => stage.rows.length === 0)) return;

        // The panel is the figure itself: one rectangle showing the current
        // stage. The card grid below stays as the no-JavaScript fallback and
        // hides once this script runs.
        const workbench = document.createElement("div");
        workbench.className = "pipeline-workbench";

        const head = document.createElement("div");
        head.className = "pipeline-head";
        const headText = document.createElement("div");
        const commandEl = document.createElement("p");
        commandEl.className = "pipeline-stage-command";
        const subtitleEl = document.createElement("p");
        subtitleEl.className = "pipeline-stage-subtitle";
        headText.append(commandEl, subtitleEl);
        const dots = document.createElement("div");
        dots.className = "pipeline-dots";
        head.append(headText, dots);

        const canvas = document.createElement("div");
        canvas.className = "pipeline-canvas";

        const controls = document.createElement("div");
        controls.className = "pipeline-controls";
        const playButton = document.createElement("button");
        playButton.type = "button";
        playButton.textContent = "Play";
        const stepButton = document.createElement("button");
        stepButton.type = "button";
        stepButton.textContent = "Step";
        const resetButton = document.createElement("button");
        resetButton.type = "button";
        resetButton.textContent = "Reset";
        const progress = document.createElement("span");
        progress.className = "pipeline-progress";
        progress.setAttribute("aria-live", "polite");
        controls.append(playButton, stepButton, resetButton, progress);

        workbench.append(head, canvas, controls);
        grid.before(workbench);
        grid.classList.add("is-hidden");

        let current = -1;
        let playing = false;
        let timer = null;

        const dotButtons = stages.map((stage, index) => {
            const dot = document.createElement("button");
            dot.type = "button";
            dot.className = "pipeline-dot";
            dot.setAttribute("aria-label", `Stage ${index + 1}: ${stage.label}`);
            dot.addEventListener("click", () => {
                stopPlayback();
                goTo(index, true);
            });
            dots.appendChild(dot);
            return dot;
        });

        function updateHead() {
            const stage = stages[current];
            commandEl.textContent = stage.label;
            subtitleEl.textContent = stage.note;
            subtitleEl.hidden = !stage.note;
            progress.textContent = `Stage ${current + 1} of ${stages.length}`;
            dotButtons.forEach((dot, index) => {
                dot.classList.toggle("is-current", index === current);
            });
        }

        function renderInstant(index) {
            canvas.textContent = "";
            for (const row of stages[index].rows) {
                canvas.appendChild(buildRow(row));
            }
            current = index;
            updateHead();
        }

        // Keep the panel height constant across stages by pinning the
        // canvas to the tallest stage's measured height. Re-measured when
        // the width changes (chip wrapping differs per screen size).
        function syncPanelHeight() {
            canvas.style.minHeight = "";
            let tallest = 0;
            for (const stage of stages) {
                canvas.textContent = "";
                for (const row of stage.rows) canvas.appendChild(buildRow(row));
                tallest = Math.max(tallest, canvas.scrollHeight);
            }
            canvas.style.minHeight = `${tallest}px`;
            renderInstant(Math.max(current, 0));
        }

        let resizeTimer = null;
        let lastWidth = workbench.clientWidth;
        const resizeObserver = new ResizeObserver(() => {
            // Ignore height-only changes (our own minHeight updates).
            if (workbench.clientWidth === lastWidth) return;
            lastWidth = workbench.clientWidth;
            clearTimeout(resizeTimer);
            resizeTimer = window.setTimeout(syncPanelHeight, 150);
        });
        resizeObserver.observe(workbench);

        // Park an element out of flow at its last position so it can fade
        // without shifting the canvas layout.
        function detach(element, rect, extraClass) {
            const canvasRect = canvas.getBoundingClientRect();
            element.style.position = "absolute";
            element.style.top = `${rect.top - canvasRect.top}px`;
            element.style.left = `${rect.left - canvasRect.left}px`;
            element.style.width = `${rect.width}px`;
            element.style.height = `${rect.height}px`;
            element.style.margin = "0";
            element.style.zIndex = "1";
            if (extraClass) element.classList.add(extraClass);
            canvas.appendChild(element);
        }

        function fadeOut(element) {
            element.style.transition = `opacity ${MORPH_MS}ms ease, transform ${MORPH_MS}ms ease`;
            void element.offsetWidth;
            element.style.opacity = "0";
            element.style.transform = "scale(0.9)";
        }

        function morphTo(target) {
            // Show the incoming command and its subtitle while the data
            // morphs, so the header describes the transition in progress.
            current = target;
            updateHead();
            const oldRowEls = Array.from(canvas.querySelectorAll(".pipeline-row"));
            const oldRows = oldRowEls.map(rowFromElement);
            const next = stages[target].rows;
            const { pairs, collapsed } = pairRows(oldRows, next);

            // Snapshot geometry before any DOM change.
            const oldRowRects = oldRowEls.map((el) => el.getBoundingClientRect());
            const oldChips = oldRowEls.map((rowEl) =>
                Array.from(rowEl.querySelectorAll(".pipeline-chip")),
            );

            // Rows that merge away leave the flow and fade in place.
            const collapsing = collapsed.map((j) => ({
                el: oldRowEls[j],
                rect: oldRowRects[j],
            }));
            for (const { el, rect } of collapsing) detach(el, rect, "is-leaving");

            // Build next-stage rows, reusing surviving chip elements.
            const pairByNew = new Map(pairs.map((p) => [p.newIndex, p.oldIndex]));
            const newRowEls = next.map((row, i) => {
                const rowEl = buildRow(row);
                const oldIndex = pairByNew.get(i);
                if (oldIndex !== undefined && oldIndex >= 0) {
                    for (const chip of Array.from(rowEl.querySelectorAll(".pipeline-chip"))) {
                        let reused = false;
                        for (const oldChip of oldChips[oldIndex]) {
                            if (
                                oldChip.dataset.col === chip.dataset.col &&
                                oldChip.textContent === chip.textContent
                            ) {
                                chip.replaceWith(oldChip);
                                reused = true;
                                break;
                            }
                        }
                        if (!reused) chip.classList.add("is-added");
                    }
                }
                return rowEl;
            });

            // Chips that drop out of a paired row fade in place.
            const dropping = [];
            pairs.forEach((pair) => {
                if (pair.oldIndex < 0) return;
                const newRowEl = newRowEls[pair.newIndex];
                for (const oldChip of oldChips[pair.oldIndex]) {
                    if (!newRowEl.contains(oldChip)) dropping.push(oldChip);
                }
            });
            for (const chip of dropping) detach(chip, chip.getBoundingClientRect(), "is-leaving");

            for (const rowEl of newRowEls) canvas.appendChild(rowEl);
            for (const pair of pairs) {
                if (pair.oldIndex >= 0) oldRowEls[pair.oldIndex].remove();
            }

            if (reducedMotion.matches) {
                for (const { el } of collapsing) el.remove();
                for (const chip of dropping) chip.remove();
                return;
            }

            // FLIP paired rows from their old positions, then play to identity.
            const flips = [];
            pairs.forEach((pair, order) => {
                const rowEl = newRowEls[pair.newIndex];
                if (pair.oldIndex < 0) {
                    rowEl.classList.add("is-entering");
                    return;
                }
                const oldRect = oldRowRects[pair.oldIndex];
                const newRect = rowEl.getBoundingClientRect();
                const dx = oldRect.left - newRect.left;
                const dy = oldRect.top - newRect.top;
                if (dx !== 0 || dy !== 0) {
                    rowEl.style.transform = `translate(${dx}px, ${dy}px)`;
                    flips.push({ el: rowEl, delay: order * ROW_STAGGER_MS });
                }
            });
            void canvas.offsetHeight;
            for (const { el, delay } of flips) {
                el.style.transition = `transform ${MORPH_MS}ms ease`;
                el.style.transitionDelay = `${delay}ms`;
            }
            for (const { el } of collapsing) fadeOut(el);
            for (const chip of dropping) fadeOut(chip);

            requestAnimationFrame(() => {
                for (const { el } of flips) el.style.transform = "";
            });

            window.setTimeout(
                () => {
                    for (const { el } of collapsing) el.remove();
                    for (const chip of dropping) chip.remove();
                    for (const { el } of flips) {
                        el.style.transition = "";
                        el.style.transitionDelay = "";
                    }
                    for (const rowEl of newRowEls) rowEl.classList.remove("is-entering");
                },
                MORPH_MS + stages.length * ROW_STAGGER_MS + 100,
            );
        }

        function goTo(index, animate) {
            const target = Math.max(0, Math.min(index, stages.length - 1));
            if (target === current && canvas.querySelector(".pipeline-row")) {
                updateHead();
                return;
            }
            if (!animate || reducedMotion.matches || current < 0) {
                renderInstant(target);
                return;
            }
            morphTo(target);
        }

        function stopPlayback() {
            playing = false;
            playButton.textContent = "Play";
            if (timer !== null) {
                clearTimeout(timer);
                timer = null;
            }
        }

        function advance() {
            if (!playing) return;
            if (current >= stages.length - 1) {
                stopPlayback();
                progress.textContent = `Stage ${stages.length} of ${stages.length} — done`;
                return;
            }
            morphTo(current + 1);
            timer = window.setTimeout(advance, STAGE_MS);
        }

        playButton.addEventListener("click", () => {
            if (playing) {
                stopPlayback();
                return;
            }
            const fresh = current >= stages.length - 1;
            if (fresh) renderInstant(0);
            playing = true;
            playButton.textContent = "Pause";
            timer = window.setTimeout(advance, fresh ? STAGE_MS : 0);
        });

        stepButton.addEventListener("click", () => {
            stopPlayback();
            goTo(current + 1, true);
        });

        // Reset returns to the starting rectangle (the raw log), not the
        // card grid — the panel is the figure now.
        resetButton.addEventListener("click", () => {
            stopPlayback();
            renderInstant(0);
        });

        syncPanelHeight();
    }

    function initAll() {
        document
            .querySelectorAll(
                '.pipeline-figure[data-player="chips"]:not([data-player-ready])',
            )
            .forEach((figure) => {
                figure.dataset.playerReady = "true";
                initFigure(figure);
            });
    }

    initAll();
    // Re-initializes after HTMX body swaps so it survives hx-boost
    // navigation (same pattern as lesson-toc.js).
    document.addEventListener("htmx:afterSettle", initAll);
})();
