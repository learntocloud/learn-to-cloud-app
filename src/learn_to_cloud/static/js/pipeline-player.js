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
                hops: (step.dataset.hops || "")
                    .split(" ")
                    .filter(Boolean)
                    .map((hop) => hop.split(">")),
                title: titleEl ? titleEl.textContent : "",
                command: labelEl ? labelEl.textContent : "",
                rows: Array.from(step.querySelectorAll(".pipeline-row")).map(
                    rowFromElement,
                ),
            };
        });
    }

    const SVG_NS = "http://www.w3.org/2000/svg";
    const HOP_MS = 600;
    const HOP_GAP_MS = 150;
    // Request and reply on the same link sit on either side of it.
    const HOP_OFFSET = 6;
    const NODE_GAP = 4;

    function svgEl(name, attrs) {
        const el = document.createElementNS(SVG_NS, name);
        for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
        return el;
    }

    /** Point where the ray from a box's center toward (tx, ty) leaves the box. */
    function edgePoint(box, tx, ty) {
        const dx = tx - box.cx;
        const dy = ty - box.cy;
        const scale = Math.min(
            dx === 0 ? Infinity : (box.w / 2 + NODE_GAP) / Math.abs(dx),
            dy === 0 ? Infinity : (box.h / 2 + NODE_GAP) / Math.abs(dy),
        );
        return { x: box.cx + dx * scale, y: box.cy + dy * scale };
    }

    /** Fraction of (dx, dy) a ray from (px, py) travels to leave the padded box. */
    function exitDistance(box, px, py, dx, dy) {
        const edgeX = box.cx + Math.sign(dx) * (box.w / 2 + NODE_GAP);
        const edgeY = box.cy + Math.sign(dy) * (box.h / 2 + NODE_GAP);
        return Math.min(
            dx === 0 ? Infinity : (edgeX - px) / dx,
            dy === 0 ? Infinity : (edgeY - py) / dy,
        );
    }

    /**
     * Map of nodes for diagrams with hops: links between nodes, with each
     * stage's hops drawn as arrows and a packet travelling along them.
     */
    function createMap(map, stages) {
        const nodes = new Map(
            Array.from(map.querySelectorAll(".pipeline-node"), (el) => [el.dataset.node, el]),
        );
        const svg = svgEl("svg", { class: "pipeline-map-links", "aria-hidden": "true" });
        map.prepend(svg);
        const packet = document.createElement("span");
        packet.className = "pipeline-packet";
        packet.setAttribute("aria-hidden", "true");
        map.appendChild(packet);

        const linkKey = ([a, b]) => [a, b].sort().join("|");
        const links = new Map();
        for (const stage of stages) {
            for (const hop of stage.hops) links.set(linkKey(hop), hop);
        }

        function boxes() {
            const origin = map.getBoundingClientRect();
            const result = new Map();
            for (const [id, el] of nodes) {
                const r = el.getBoundingClientRect();
                result.set(id, {
                    cx: r.left - origin.left + r.width / 2,
                    cy: r.top - origin.top + r.height / 2,
                    w: r.width,
                    h: r.height,
                });
            }
            return result;
        }

        function hopGeometry(box, [from, to]) {
            const a = box.get(from);
            const b = box.get(to);
            const dx = b.cx - a.cx;
            const dy = b.cy - a.cy;
            const len = Math.hypot(dx, dy) || 1;
            const nx = (-dy / len) * HOP_OFFSET;
            const ny = (dx / len) * HOP_OFFSET;
            // Clip the offset line against the real node boxes so the
            // arrow never starts or ends inside a node.
            const ta = exitDistance(a, a.cx + nx, a.cy + ny, dx, dy);
            const tb = exitDistance(b, b.cx + nx, b.cy + ny, -dx, -dy);
            return {
                start: { x: a.cx + nx + dx * ta, y: a.cy + ny + dy * ta },
                end: { x: b.cx + nx - dx * tb, y: b.cy + ny - dy * tb },
            };
        }

        function arrowHead(start, end) {
            const angle = Math.atan2(end.y - start.y, end.x - start.x);
            const size = 7;
            const points = [0, 2.6, -2.6].map((spread, k) => {
                if (k === 0) return `${end.x},${end.y}`;
                const back = angle + Math.PI + spread * 0.17;
                return `${end.x + Math.cos(back) * size},${end.y + Math.sin(back) * size}`;
            });
            return svgEl("polygon", { class: "pipeline-hop-head", points: points.join(" ") });
        }

        function show(index, animate) {
            for (const anim of packet.getAnimations()) anim.cancel();
            svg.textContent = "";
            svg.setAttribute("width", map.clientWidth);
            svg.setAttribute("height", map.clientHeight);
            const box = boxes();
            const visited = new Set();
            for (let k = 0; k <= index; k += 1) {
                for (const hop of stages[k].hops) visited.add(linkKey(hop));
            }
            for (const [key, [a, b]] of links) {
                const start = edgePoint(box.get(a), box.get(b).cx, box.get(b).cy);
                const end = edgePoint(box.get(b), box.get(a).cx, box.get(a).cy);
                svg.appendChild(
                    svgEl("line", {
                        class: visited.has(key) ? "pipeline-link is-visited" : "pipeline-link",
                        x1: start.x,
                        y1: start.y,
                        x2: end.x,
                        y2: end.y,
                    }),
                );
            }
            const hops = stages[index].hops;
            const active = new Set(hops.flat());
            for (const [id, el] of nodes) el.classList.toggle("is-active", active.has(id));

            hops.forEach((hop, k) => {
                const { start, end } = hopGeometry(box, hop);
                const line = svgEl("line", {
                    class: "pipeline-hop",
                    x1: start.x,
                    y1: start.y,
                    x2: end.x,
                    y2: end.y,
                });
                const head = arrowHead(start, end);
                svg.append(line, head);
                if (!animate) return;
                const delay = k * (HOP_MS + HOP_GAP_MS);
                const length = Math.hypot(end.x - start.x, end.y - start.y);
                line.style.strokeDasharray = `${length}`;
                line.animate(
                    [{ strokeDashoffset: length }, { strokeDashoffset: 0 }],
                    { duration: HOP_MS, delay, easing: "ease-in-out", fill: "both" },
                );
                head.animate([{ opacity: 0 }, { opacity: 1 }], {
                    duration: 120,
                    delay: delay + HOP_MS - 60,
                    fill: "both",
                });
                packet.animate(
                    [
                        { transform: `translate(${start.x}px, ${start.y}px)`, opacity: 1 },
                        { transform: `translate(${end.x}px, ${end.y}px)`, opacity: 1 },
                    ],
                    { duration: HOP_MS, delay, easing: "ease-in-out" },
                );
            });
        }

        return { show };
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

        // A map moves into the panel above the chips; without JavaScript it
        // stays above the card grid as a legend of who is involved.
        const mapEl = figure.querySelector(".pipeline-map");
        const map =
            mapEl && stages.some((stage) => stage.hops.length > 0)
                ? createMap(mapEl, stages)
                : null;
        if (mapEl) workbench.insertBefore(mapEl, canvas);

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
            if (map) map.show(index, false);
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
            if (map) map.show(target, true);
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
