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
     * Pair old-stage rows with new-stage rows by shared-column value matches.
     * Highest-scoring pairs claim rows first across the whole stage, so an
     * inserted row cannot steal an unchanged row's exact match; ties keep
     * source order. Returns the pair list (oldIndex -1 = animate in) and
     * collapsed old-row indexes.
     */
    function pairRows(oldRows, newRowRows) {
        const candidates = [];
        for (let i = 0; i < newRowRows.length; i += 1) {
            for (let j = 0; j < oldRows.length; j += 1) {
                const score = pairScore(oldRows[j], newRowRows[i]);
                if (score > 0) candidates.push({ score, i, j });
            }
        }
        candidates.sort((a, b) => b.score - a.score || a.i - b.i || a.j - b.j);
        const oldFor = new Array(newRowRows.length).fill(-1);
        const used = new Set();
        for (const { i, j } of candidates) {
            if (oldFor[i] !== -1 || used.has(j)) continue;
            oldFor[i] = j;
            used.add(j);
        }
        const pairs = oldFor.map((oldIndex, newIndex) => ({ oldIndex, newIndex }));
        const collapsed = [];
        for (let j = 0; j < oldRows.length; j += 1) {
            if (!used.has(j)) collapsed.push(j);
        }
        return { pairs, collapsed };
    }

    /** Index of the new row a collapsed row merges into, or -1 if none shares a value. */
    function mergeTarget(oldRow, newRows) {
        const oldMap = rowMap(oldRow);
        let best = -1;
        let bestScore = 0;
        newRows.forEach((row, i) => {
            if (!row.some((cell) => oldMap[cell.col] === cell.value)) return;
            const score = pairScore(oldRow, row);
            if (score > bestScore) {
                best = i;
                bestScore = score;
            }
        });
        return best;
    }

    /**
     * Lines a file cell gains when its new value only appends to the old
     * one, or null when the change is anything else (edit, delete).
     */
    function appendedLines(oldValue, newValue) {
        const oldLines = oldValue.split("\n");
        const newLines = newValue.split("\n");
        if (newLines.length <= oldLines.length) return null;
        if (!oldLines.every((line, k) => line === newLines[k])) return null;
        return newLines.slice(oldLines.length);
    }

    if (typeof module !== "undefined" && module.exports) {
        module.exports = { pairRows, pairScore, appendedLines, mergeTarget };
        return;
    }

    /* ---------- DOM player ---------- */

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    // Columns whose cells hold several lines (split on "\n").
    const MULTILINE = new Set(["file", "terminal"]);

    function chipSlug(column) {
        return (
            column
                .toLowerCase()
                .replace(/[^a-z0-9]+/g, "-")
                .replace(/^-|-$/g, "") || "chip"
        );
    }

    function buildFileLine(text) {
        const line = document.createElement("span");
        line.className = "pipeline-file-line";
        line.textContent = text;
        return line;
    }

    function buildChip(column, value) {
        const chip = document.createElement("span");
        chip.className = `pipeline-chip chip-${chipSlug(column)}`;
        chip.dataset.col = column;
        if (MULTILINE.has(column)) {
            for (const text of value.split("\n")) chip.appendChild(buildFileLine(text));
        } else {
            chip.textContent = value;
        }
        return chip;
    }

    function chipValue(chip) {
        if (!MULTILINE.has(chip.dataset.col)) return chip.textContent;
        return Array.from(
            chip.querySelectorAll(".pipeline-file-line"),
            (line) => line.textContent,
        ).join("\n");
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
            value: chipValue(chip),
        }));
    }

    function readStages(figure) {
        return Array.from(figure.querySelectorAll(".pipeline-step")).map((step) => {
            const titleEl = step.querySelector(".pipeline-title");
            const labelEl = step.querySelector(".pipeline-label");
            return {
                title: titleEl ? titleEl.textContent : "",
                command: labelEl ? labelEl.textContent : "",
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
        headText.className = "pipeline-head-text";
        const titleEl = document.createElement("p");
        titleEl.className = "pipeline-stage-title";
        const commandEl = document.createElement("p");
        commandEl.className = "pipeline-stage-command";
        headText.append(titleEl, commandEl);
        const dots = document.createElement("div");
        dots.className = "pipeline-dots";
        head.append(headText, dots);

        const canvas = document.createElement("div");
        canvas.className = "pipeline-canvas";

        const controls = document.createElement("div");
        controls.className = "pipeline-controls";
        const stepButton = document.createElement("button");
        stepButton.type = "button";
        stepButton.textContent = "Step";
        const resetButton = document.createElement("button");
        resetButton.type = "button";
        resetButton.textContent = "Reset";
        const progress = document.createElement("span");
        progress.className = "pipeline-progress";
        progress.setAttribute("aria-live", "polite");
        controls.append(stepButton, resetButton, progress);

        workbench.append(head, canvas, controls);
        grid.before(workbench);
        grid.classList.add("is-hidden");

        let current = -1;

        const dotButtons = stages.map((stage, index) => {
            const dot = document.createElement("button");
            dot.type = "button";
            dot.className = "pipeline-dot";
            dot.setAttribute("aria-label", `Stage ${index + 1}: ${stage.title}`);
            dot.addEventListener("click", () => {
                goTo(index, true);
            });
            dots.appendChild(dot);
            return dot;
        });

        function showHeading(stage) {
            titleEl.textContent = stage.title;
            commandEl.textContent = stage.command;
            commandEl.hidden = !stage.command;
        }

        function updateHead() {
            showHeading(stages[current]);
            progress.textContent = `Stage ${current + 1} of ${stages.length}`;
            const atEnd = current >= stages.length - 1;
            if (atEnd && document.activeElement === stepButton) resetButton.focus();
            stepButton.disabled = atEnd;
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
        // header and canvas to the tallest stage's measured heights.
        // Re-measured when the width changes (wrapping differs per screen).
        function syncPanelHeight() {
            canvas.style.minHeight = "";
            canvas.style.removeProperty("--pipeline-key-w");
            headText.style.minHeight = "";
            let tallest = 0;
            let tallestHead = 0;
            let widestKey = 0;
            for (const stage of stages) {
                canvas.textContent = "";
                for (const row of stage.rows) canvas.appendChild(buildRow(row));
                for (const key of canvas.querySelectorAll(".chip-location, .chip-who")) {
                    widestKey = Math.max(widestKey, key.getBoundingClientRect().width);
                }
                tallest = Math.max(tallest, canvas.scrollHeight);
                showHeading(stage);
                tallestHead = Math.max(tallestHead, headText.offsetHeight);
            }
            // Re-measure height with the aligned label width applied.
            if (widestKey > 0) {
                canvas.style.setProperty("--pipeline-key-w", `${Math.ceil(widestKey)}px`);
                tallest = 0;
                for (const stage of stages) {
                    canvas.textContent = "";
                    for (const row of stage.rows) canvas.appendChild(buildRow(row));
                    tallest = Math.max(tallest, canvas.scrollHeight);
                }
            }
            canvas.style.minHeight = `${tallest}px`;
            headText.style.minHeight = `${tallestHead}px`;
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

        function fadeOut(element, dx = 0, dy = 0, origin = "") {
            element.style.transformOrigin = origin;
            element.style.transition = `opacity ${MORPH_MS}ms ease, transform ${MORPH_MS}ms ease`;
            void element.offsetWidth;
            element.style.opacity = "0";
            element.style.transform = `translate(${dx}px, ${dy}px) scale(0.9)`;
        }

        function morphTo(target) {
            // Show the incoming title and command while the data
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
            const oldChipRects = new Map(
                oldChips.flat().map((chip) => [chip, chip.getBoundingClientRect()]),
            );
            // Chips carried over from an earlier morph may still wear the
            // pop-in animation classes; its filled end state pins opacity
            // and would defeat fadeOut(), so clear them first.
            for (const chips of oldChips) {
                for (const chip of chips) {
                    for (const el of [chip, ...chip.querySelectorAll(".is-added")]) {
                        el.classList.remove("is-added", "is-confirmed");
                        el.style.animationDelay = "";
                    }
                }
            }

            // Rows that merge away leave the flow and fade in place.
            const collapsing = collapsed.map((j) => ({
                el: oldRowEls[j],
                rect: oldRowRects[j],
                target: mergeTarget(oldRows[j], next),
            }));
            for (const { el, rect } of collapsing) detach(el, rect, "is-leaving");

            // Build next-stage rows, reusing surviving chip elements.
            const pairByNew = new Map(pairs.map((p) => [p.newIndex, p.oldIndex]));
            const addedByNew = new Map();
            const newRowEls = next.map((row, i) => {
                const rowEl = buildRow(row);
                const oldIndex = pairByNew.get(i);
                if (oldIndex === undefined || oldIndex < 0) {
                    rowEl.classList.add("is-entering");
                    return rowEl;
                }
                const added = [];
                for (const chip of Array.from(rowEl.querySelectorAll(".pipeline-chip"))) {
                    const value = chipValue(chip);
                    let reused = false;
                    for (const oldChip of oldChips[oldIndex]) {
                        if (oldChip.dataset.col !== chip.dataset.col) continue;
                        if (chipValue(oldChip) === value) {
                            chip.replaceWith(oldChip);
                            reused = true;
                            break;
                        }
                        // A file that only gained lines keeps its box; just
                        // the new lines pop in.
                        const extra =
                            MULTILINE.has(chip.dataset.col)
                                ? appendedLines(chipValue(oldChip), value)
                                : null;
                        if (extra) {
                            for (const text of extra) {
                                const line = buildFileLine(text);
                                line.classList.add("is-added");
                                oldChip.appendChild(line);
                                added.push(line);
                            }
                            chip.replaceWith(oldChip);
                            reused = true;
                            break;
                        }
                    }
                    if (!reused) {
                        chip.classList.add("is-added");
                        added.push(chip);
                    }
                }
                if (added.length > 0) addedByNew.set(i, added);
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
            // New content waits for any fade-out, then appears top to
            // bottom so the eye is never pulled to a bottom row first.
            const appearBase = dropping.length > 0 || collapsing.length > 0 ? 350 : 150;
            newRowEls.forEach((rowEl, i) => {
                const delay = `${appearBase + i * 120}ms`;
                if (rowEl.classList.contains("is-entering")) {
                    rowEl.style.animationDelay = delay;
                }
                for (const chip of addedByNew.get(i) ?? []) {
                    chip.style.animationDelay = delay;
                }
            });
            for (const chip of dropping) detach(chip, oldChipRects.get(chip), "is-leaving");

            for (const rowEl of newRowEls) canvas.appendChild(rowEl);
            for (const pair of pairs) {
                if (pair.oldIndex >= 0) oldRowEls[pair.oldIndex].remove();
            }

            if (reducedMotion.matches) {
                for (const { el } of collapsing) el.remove();
                for (const chip of dropping) chip.remove();
                return;
            }

            // A stage identical to the last one (an idempotent step) would
            // look like a dead button, so its chips pulse once instead.
            const unchanged =
                next.length === oldRows.length &&
                pairs.every((pair) => pair.oldIndex === pair.newIndex) &&
                addedByNew.size === 0 &&
                dropping.length === 0 &&
                collapsing.length === 0;
            if (unchanged) {
                canvas.querySelectorAll(".pipeline-chip").forEach((chip, k) => {
                    chip.classList.remove("is-confirmed");
                    void chip.offsetWidth;
                    chip.style.animationDelay = `${k * ROW_STAGGER_MS}ms`;
                    chip.classList.add("is-confirmed");
                });
            }

            // Merging rows slide onto the shared chip in the row they
            // merge into, so a collapse reads as "these became one".
            const merges = collapsing.map(({ el, rect, target }) => {
                if (target < 0) return { el, dx: 0, dy: 0 };
                for (const oldChip of el.querySelectorAll(".pipeline-chip")) {
                    const value = chipValue(oldChip);
                    const match = Array.from(
                        newRowEls[target].querySelectorAll(".pipeline-chip"),
                    ).find((c) => c.dataset.col === oldChip.dataset.col && chipValue(c) === value);
                    if (!match) continue;
                    const from = oldChipRects.get(oldChip);
                    const to = match.getBoundingClientRect();
                    // Shrink around the shared chip so it lands on its match.
                    const origin = `${from.left - rect.left + from.width / 2}px ${from.top - rect.top + from.height / 2}px`;
                    return { el, dx: to.left - from.left, dy: to.top - from.top, origin };
                }
                return { el, dx: 0, dy: 0 };
            });

            // FLIP paired rows from their old positions, then play to identity.
            const flips = [];
            pairs.forEach((pair, order) => {
                const rowEl = newRowEls[pair.newIndex];
                if (pair.oldIndex < 0) return;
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
            for (const { el, dx, dy, origin } of merges) fadeOut(el, dx, dy, origin);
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

        stepButton.addEventListener("click", () => {
            goTo(current + 1, true);
        });

        // Reset returns to the starting rectangle (the raw log), not the
        // card grid — the panel is the figure now.
        resetButton.addEventListener("click", () => {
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
