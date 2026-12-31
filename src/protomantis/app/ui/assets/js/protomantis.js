// The gestures and shortcuts that run in the browser alone. ui/scripts.py adds this script and
// calls it with the names of the state keys and server triggers; templates reach it through
// `utils.protomantis`.
function setupProtoMantis(config) {
    const { keys, triggers, canvasRef, fileInputRef, accents, maxResults } = config;
    const { themeStorageKey, accentStorageKey, graphStorageKey } = config;
    const trame = window.trame;
    const getCanvas = () => trame.refs[canvasRef];
    const getPane = () => document.querySelector('.graph-canvas');

    // ── Values under the pointer ─────────────────────────────────────────────────────────────
    // One call at a time per input, always with the newest value: a slow graph then skips
    // steps of a drag instead of falling behind it.
    const pendingValues = {};
    const runningInputs = new Set();

    function setDraft(id, value) {
        const drafts = { ...trame.state.get(keys.drafts) };
        if (value === undefined) {
            delete drafts[id];
        } else {
            drafts[id] = value;
        }
        trame.state.set(keys.drafts, drafts);
    }

    async function setInput(nodeId, inputName, value) {
        const id = `${nodeId}.${inputName}`;
        setDraft(id, value);
        pendingValues[id] = value;
        if (runningInputs.has(id)) {
            return;
        }
        runningInputs.add(id);
        try {
            while (id in pendingValues) {
                const next = pendingValues[id];
                delete pendingValues[id];
                await trame.trigger(triggers.setInput, [nodeId, inputName, next]);
            }
        } finally {
            runningInputs.delete(id);
            setDraft(id, undefined);
        }
    }

    // The number that someone typed, kept within the limits of its input, as the components do
    // without a word; an empty field gives null, for the default.
    function parseNumber(text, port) {
        if (text === '') {
            return null;
        }
        const number = port.kind === 'integer' ? Math.round(Number(text)) : Number(text);
        return Math.min(Math.max(number, port.minimum ?? -Infinity), port.maximum ?? Infinity);
    }

    // Press on a number and move sideways to change it; a click without moving selects it, to type.
    // Each step is a change event, so that the number takes the way of a typed one.
    function startNumberDrag(event, port) {
        const field = event.currentTarget;
        // In a field that someone types in, the pointer selects text
        if (event.button || field === document.activeElement) {
            return;
        }
        // Finish what was typed elsewhere, and keep the browser from starting to type here
        document.activeElement?.blur();
        field.addEventListener('mousedown', (press) => press.preventDefault(), { once: true });

        const start = Number(field.value);
        const size = start ? 10 ** (Math.floor(Math.log10(Math.abs(start))) - 1) : 0.1;
        const step = port.step || size;
        let numSteps = 0;
        let isDragged = false;
        const move = (moveEvent) => {
            const distance = moveEvent.clientX - event.clientX;
            if (!isDragged && Math.abs(distance) < 4) {
                return;
            }
            isDragged = true;
            const newNumSteps = Math.round(distance / 4);
            if (newNumSteps !== numSteps) {
                numSteps = newNumSteps;
                // Without the noise of binary fractions, such as 0.30000000000000004
                field.value = Number((start + numSteps * step).toPrecision(12));
                field.dispatchEvent(new Event('change'));
            }
        };
        const stop = (stopEvent) => {
            field.removeEventListener('pointermove', move);
            field.removeEventListener('pointerup', stop);
            field.removeEventListener('pointercancel', stop);
            if (!isDragged && stopEvent.type === 'pointerup') {
                field.focus();
                field.select();
            }
        };
        field.setPointerCapture(event.pointerId);
        field.addEventListener('pointermove', move);
        field.addEventListener('pointerup', stop);
        field.addEventListener('pointercancel', stop);
    }

    // Turn a dial: it points at the pointer, by its notches of 15 degrees or, outside the dial, by
    // the degree. Going round counts on, unless the limits of the input leave one place for it.
    function startDialDrag(event, nodeId, port, value) {
        if (event.button) {
            return;
        }
        const dial = event.currentTarget;
        const minimum = port.minimum ?? -Infinity;
        const maximum = port.maximum ?? Infinity;
        let angle = Number(value);
        event.preventDefault();
        document.activeElement?.blur();
        dial.classList.add('angle-dial--open');
        const box = dial.querySelector('.angle-dial__face').getBoundingClientRect();
        const move = ({ clientX, clientY }) => {
            const x = clientX - (box.left + box.width / 2);
            const y = box.top + box.width / 2 - clientY;
            const distance = Math.hypot(x, y);
            // Too close to the middle to tell a direction, as when a small dial is pressed
            if (distance < 12) {
                return;
            }
            const snap = distance < box.width / 2 ? 15 : 1;
            const direction = Math.round((Math.atan2(y, x) * 180) / Math.PI / snap) * snap;
            const nearest = direction + 360 * Math.round((angle - direction) / 360);
            const turns = [nearest - 360, nearest, nearest + 360];
            const getOvershoot = (turn) => Math.max(minimum - turn, turn - maximum, 0);
            turns.sort(
                (a, b) => getOvershoot(a) - getOvershoot(b) || Math.abs(a - angle) - Math.abs(b - angle),
            );
            const newAngle = Math.min(Math.max(turns[0], minimum), maximum);
            if (newAngle !== angle) {
                angle = newAngle;
                setInput(nodeId, port.name, angle);
            }
        };
        const stop = () => {
            dial.classList.remove('angle-dial--open');
            dial.removeEventListener('pointermove', move);
            dial.removeEventListener('pointerup', stop);
            dial.removeEventListener('pointercancel', stop);
        };
        dial.setPointerCapture(event.pointerId);
        dial.addEventListener('pointermove', move);
        dial.addEventListener('pointerup', stop);
        dial.addEventListener('pointercancel', stop);
        move(event);
    }

    // The path of the part of a dial from zero to an angle, in SVG's coordinates.
    function buildSector(angle, radius) {
        if (Math.abs(angle) >= 360) {
            return `M${-radius} 0a${radius} ${radius} 0 1 0 ${2 * radius} 0a${radius} ${radius} 0 1 0 ${-2 * radius} 0`;
        }
        const x = radius * Math.cos((angle * Math.PI) / 180);
        const y = -radius * Math.sin((angle * Math.PI) / 180);
        const isLarge = Math.abs(angle) > 180 ? 1 : 0;
        return `M0 0H${radius}A${radius} ${radius} 0 ${isLarge} ${angle > 0 ? 0 : 1} ${x} ${y}Z`;
    }

    // ── The library ──────────────────────────────────────────────────────────────────────────

    // The entries that hold every word of the query, best first: names that start with it, then
    // shorter names, so "cone" gives Cone before vtkConeSource.
    function searchLibrary(entries, query) {
        const text = (query || '').trim().toLowerCase();
        const words = text.split(/\s+/);
        const found = [];
        entries.forEach((entry, order) => {
            const name = entry.name.toLowerCase();
            const all = `${name} ${entry.category.toLowerCase()} ${entry.summary.toLowerCase()}`;
            if (!words.every((word) => all.includes(word))) {
                return;
            }
            const bareName = name.replace(/^(vtk|np\.)/, '');
            let rank = 3;
            if (name === text) {
                rank = 0;
            } else if (name.startsWith(text) || bareName.startsWith(text)) {
                rank = 1;
            } else if (name.includes(text)) {
                rank = 2;
            }
            found.push({ entry, rank, order });
        });
        found.sort(
            (a, b) =>
                a.rank - b.rank ||
                (a.rank && a.rank < 3 ? a.entry.name.length - b.entry.name.length : 0) ||
                a.order - b.order,
        );
        return found.slice(0, maxResults).map((item) => item.entry);
    }

    function groupLibrary(entries) {
        const groups = new Map();
        for (const entry of entries) {
            if (!groups.has(entry.category)) {
                groups.set(entry.category, []);
            }
            groups.get(entry.category).push(entry);
        }
        return [...groups].map(([name, items]) => ({ name, items }));
    }

    // ── The canvas ───────────────────────────────────────────────────────────────────────────

    // Add a node at a point of the page, or in the middle of the canvas.
    function addNode(componentId, point) {
        const box = getPane().getBoundingClientRect();
        const middle = { x: box.left + box.width / 2 - 80, y: box.top + box.height / 2 - 40 };
        const position = getCanvas().screenToFlowCoordinate(point || middle);
        trame.trigger(triggers.addNode, [componentId, position.x, position.y]);
    }

    function addSearchedNode(entry) {
        const search = trame.state.get(keys.search);
        if (entry && search) {
            addNode(entry.id, { x: search.pageX, y: search.pageY });
        }
        closeSearch();
    }

    function openSearch(event) {
        const box = getPane().getBoundingClientRect();
        trame.state.set(keys.searchQuery, '');
        trame.state.set(keys.search, {
            // Kept inside the canvas, whose edges would cut the list off
            x: Math.max(8, Math.min(event.clientX - box.left, box.width - 300)),
            y: Math.max(8, Math.min(event.clientY - box.top, box.height - 340)),
            pageX: event.clientX,
            pageY: event.clientY,
        });
    }

    function closeSearch() {
        trame.state.set(keys.search, null);
    }

    function onNodesChange(changes) {
        if (!changes.some((change) => change.type === 'select')) {
            return;
        }
        // The canvas applies the changes right after this event
        setTimeout(() => {
            const ids = getCanvas().getSelectedNodes.map((node) => node.id);
            const previous = trame.state.get(keys.selectedIds);
            if (ids.join() !== previous.join()) {
                trame.state.set(keys.selectedIds, ids);
            }
        });
    }

    function onDragStop(event) {
        const positions = {};
        for (const node of event.nodes) {
            positions[node.id] = { x: node.position.x, y: node.position.y };
        }
        trame.trigger(triggers.moveNodes, [positions]);
    }

    // A drag from a wired input takes the end of its wire along: Vue Flow moves a wire only by
    // the bit next to the port, so the press goes on to there. Of several wires, the selected one
    // or else the newest.
    function pickUpWire(event) {
        const port = event.target.closest('.vue-flow__handle.target');
        if (!port || event.button || event.touches?.length > 1) {
            return;
        }
        const wires = getCanvas().getEdges.filter(
            (edge) => edge.target === port.dataset.nodeid && edge.targetHandle === port.dataset.handleid,
        );
        const wire = wires.find((edge) => edge.selected) || wires.at(-1);
        if (!wire) {
            return;
        }
        const wireEnd = getPane().querySelector(
            `.vue-flow__edge[data-id="${CSS.escape(wire.id)}"] .vue-flow__edgeupdater-target`,
        );
        const { clientX, clientY } = event.touches?.[0] || event;
        event.stopPropagation();
        wireEnd.dispatchEvent(new MouseEvent('mousedown', { bubbles: true, clientX, clientY }));
    }

    let isWireMoved = false;

    function onWireMoveStart() {
        isWireMoved = false;
    }

    // Only for a drop on a port that fits; comes before the end
    function onWireMove({ edge, connection }) {
        isWireMoved = true;
        trame.trigger(triggers.moveWire, [edge.id, connection]);
    }

    // A drop on empty canvas removes the wire; anywhere else it goes back
    function onWireMoveEnd({ event, edge }) {
        const { clientX, clientY } = event.changedTouches?.[0] || event;
        const target = document.elementFromPoint(clientX, clientY);
        if (!isWireMoved && target?.matches('.vue-flow__pane')) {
            trame.trigger(triggers.removeItems, [[], [edge.id]]);
        }
    }

    function removeSelection() {
        const nodeIds = getCanvas().getSelectedNodes.map((node) => node.id);
        const wireIds = getCanvas().getSelectedEdges.map((edge) => edge.id);
        if (nodeIds.length || wireIds.length) {
            trame.trigger(triggers.removeItems, [nodeIds, wireIds]);
        }
    }

    // ── Keyboard ─────────────────────────────────────────────────────────────────────────────

    function onKeyDown(event) {
        if (event.key === 'Escape') {
            closeSearch();
        }
        const key = event.key.toLowerCase();
        const hasModifier = event.ctrlKey || event.metaKey;
        if (hasModifier && key === 's') {
            // Also while typing: the browser would save the page
            event.preventDefault();
            if (!event.repeat) {
                saveFile(event.shiftKey);
            }
            return;
        }
        // Typing in a field keeps the browser's own keys
        if (event.target.closest('input, textarea, [contenteditable], .v-overlay')) {
            return;
        }
        if (key === 'delete' || key === 'backspace') {
            removeSelection();
        } else if (hasModifier && (key === 'y' || (key === 'z' && event.shiftKey))) {
            trame.trigger(triggers.redo);
        } else if (hasModifier && key === 'z') {
            trame.trigger(triggers.undo);
        } else if (hasModifier && key === 'd') {
            const nodeIds = getCanvas().getSelectedNodes.map((node) => node.id);
            if (nodeIds.length) {
                trame.trigger(triggers.duplicateNodes, [nodeIds]);
            }
        } else {
            return;
        }
        event.preventDefault();
    }

    // ── Files ────────────────────────────────────────────────────────────────────────────────

    // Files of this page that the browser can write to again, by the id that the server gives them.
    // Only Chrome and Edge have them, on localhost and HTTPS; elsewhere a save is a download.
    const canWriteFiles = 'showSaveFilePicker' in window;
    const fileHandles = {};
    const yamlTypes = { description: 'ProtoMantis graph', accept: { 'application/yaml': ['.yaml', '.yml'] } };
    const jsonTypes = { description: 'Graph from an earlier version', accept: { 'application/json': ['.json'] } };

    async function openFile() {
        if (!canWriteFiles) {
            trame.refs[fileInputRef].click();
            return;
        }
        try {
            const accept = { ...yamlTypes.accept, ...jsonTypes.accept };
            const [handle] = await window.showOpenFilePicker({
                id: 'graph',
                types: [{ ...yamlTypes, accept }],
            });
            const fileId = await openGraph(await handle.getFile());
            if (fileId) {
                fileHandles[fileId] = handle;
            }
        } catch (error) {
            reportFileError(error, "Can't open the file");
        }
    }

    async function openInputFile(event) {
        const input = event.target;
        if (input.files[0]) {
            await openGraph(input.files[0]);
        }
        // So that the same file can be opened again
        input.value = '';
    }

    async function openGraph(file) {
        const fileId = await trame.trigger(triggers.openDocument, [await file.text()]);
        if (fileId) {
            fitNewGraph();
        }
        return fileId;
    }

    let isSaving = false;

    // Save to the graph's file, or to one that the user picks: at the first save, and for Save as.
    async function saveFile(isNewFile = false) {
        if (isSaving) {
            return;
        }
        isSaving = true;
        try {
            // Finish what is being typed, so that the file has it
            document.activeElement?.blur();
            const fileId = trame.state.get(keys.fileId);
            const stem = document
                .querySelector('.title-bar__name')
                .value.replace(/[^\w.-]+/g, '-')
                .replace(/^[-.]+|[-.]+$/g, '');
            const fileName = `${stem || 'graph'}.yaml`;

            if (trame.state.get(keys.hasPath) && !isNewFile) {
                await waitForInputs();
                await trame.trigger(triggers.saveToPath);
            } else if (canWriteFiles) {
                // Before anything slow: the browser shows its dialogs only right after a key or click
                const handle =
                    (!isNewFile && fileHandles[fileId]) ||
                    (await window.showSaveFilePicker({
                        id: 'graph',
                        suggestedName: fileName,
                        types: [yamlTypes],
                    }));
                if ((await handle.requestPermission({ mode: 'readwrite' })) !== 'granted') {
                    showMessage(`Not saved: the browser may not write to ${handle.name}`);
                    return;
                }
                await waitForInputs();
                const content = await trame.trigger(triggers.serializeDocument, [handle.name]);
                const writable = await handle.createWritable();
                await writable.write(content);
                await writable.close();
                fileHandles[fileId] = handle;
                await trame.trigger(triggers.confirmSaved, [fileId, content]);
                showMessage(`Saved to ${handle.name}`);
            } else {
                await waitForInputs();
                const content = await trame.trigger(triggers.serializeDocument, [fileName]);
                const url = URL.createObjectURL(new Blob([content], { type: 'application/yaml' }));
                downloadUrl(url, fileName);
                URL.revokeObjectURL(url);
                await trame.trigger(triggers.confirmSaved, [fileId, content]);
            }
        } catch (error) {
            reportFileError(error, "Can't save the file");
        } finally {
            isSaving = false;
        }
    }

    function reportFileError(error, text) {
        // The user closed the browser's dialog
        if (error.name !== 'AbortError') {
            showMessage(`${text}: ${error.message}`);
        }
    }

    // Until the values that were just typed or dragged are on their way to the server. Trame sends a
    // trigger with arguments a moment later than one without, so there is always a wait.
    async function waitForInputs() {
        do {
            await new Promise((resolve) => setTimeout(resolve, 20));
        } while (runningInputs.size);
    }

    // The canvas is read right after a render, in the same task: WebGL clears it once shown.
    function saveScreenshot(viewRef, name) {
        const view = trame.refs[viewRef];
        view.render();
        downloadUrl(view.canvas.toDataURL('image/png'), `${name || 'geometry'}.png`);
    }

    function downloadUrl(url, fileName) {
        const link = document.createElement('a');
        link.href = url;
        link.download = fileName;
        link.click();
    }

    function fitCanvas() {
        getCanvas().fitView({ padding: 0.15, maxZoom: 1 });
    }

    function fitNewGraph() {
        // After the canvas has measured the new nodes
        setTimeout(fitCanvas, 200);
    }

    // A pinch on a trackpad comes as a wheel event with ctrlKey and small steps. Vue Flow scales
    // these up on a Mac only, which leaves the pinch very slow elsewhere, and has no setting for it.
    // The limit is for the mouse wheel with Ctrl held, whose steps are large.
    function strengthenPinchZoom() {
        const zoom = getCanvas().d3Zoom;
        const getDelta = zoom.wheelDelta();
        zoom.wheelDelta((event) =>
            event.ctrlKey ? Math.max(-0.4, Math.min(0.4, -0.02 * event.deltaY)) : getDelta(event),
        );
    }

    function showMessage(text) {
        trame.state.set(keys.message, text);
        trame.state.set(keys.hasMessage, true);
    }

    // ── The open graph, which the browser keeps for when the server no longer has it ─────────
    // The tab's own storage comes first, so that each tab goes on with its own graph; a new tab
    // goes on with the last one that changed.
    const restoringStorageKey = `${graphStorageKey}.restoring`;

    function keepGraph(content) {
        for (const storageName of ['sessionStorage', 'localStorage']) {
            try {
                window[storageName].setItem(graphStorageKey, content);
            } catch {
                // Storage is off or full: the graph lasts as long as the server
            }
        }
    }

    async function restoreGraph() {
        let content = null;
        let hasFailed = false;
        try {
            content = sessionStorage.getItem(graphStorageKey) ?? localStorage.getItem(graphStorageKey);
            hasFailed = localStorage.getItem(restoringStorageKey) !== null;
            localStorage.removeItem(restoringStorageKey);
        } catch {
            // Storage is off: there is nothing to restore
        }
        if (!content) {
            return;
        }
        // Such as a graph that crashes VTK: without this, the app would never start again
        if (hasFailed) {
            const text = 'Your last graph was left out, as the app stopped on it. Reload to try again.';
            // The page draws no message that comes while it is being built
            setTimeout(() => showMessage(text));
            return;
        }
        try {
            localStorage.setItem(restoringStorageKey, '');
        } catch {
            // Full: the graph is restored without this guard
        }
        const isRestored = await trame.trigger(triggers.restoreDocument, [content]);
        localStorage.removeItem(restoringStorageKey);
        if (isRestored) {
            fitNewGraph();
        }
    }

    // ── The handle between the graph and the 3D view ─────────────────────────────────────────

    function startResize(event) {
        const handle = event.currentTarget;
        const split = handle.parentElement;
        handle.setPointerCapture(event.pointerId);
        const move = (moveEvent) => {
            const box = split.getBoundingClientRect();
            const isStacked = getComputedStyle(split).flexDirection === 'column';
            const share = isStacked
                ? (moveEvent.clientY - box.top) / box.height
                : (moveEvent.clientX - box.left) / box.width;
            const percentage = Math.min(80, Math.max(20, share * 100));
            split.style.setProperty('--share-graph', `${percentage}%`);
        };
        const stop = () => {
            handle.removeEventListener('pointermove', move);
            handle.removeEventListener('pointerup', stop);
            handle.removeEventListener('pointercancel', stop);
        };
        handle.addEventListener('pointermove', move);
        handle.addEventListener('pointerup', stop);
        handle.addEventListener('pointercancel', stop);
    }

    // ── The theme and the accent, which each browser keeps for itself ────────────────────────

    function readChoice(storageKey, names, fallback) {
        try {
            const name = window.localStorage.getItem(storageKey);
            return names.includes(name) ? name : fallback;
        } catch {
            return fallback;
        }
    }

    function writeChoice(storageKey, name) {
        try {
            window.localStorage.setItem(storageKey, name);
        } catch {
            // Storage is off or full: the choice lasts for this page only
        }
    }

    // Everything on the page that has the accent takes it from Vuetify's primary color, except
    // the logo and the browser tab's icon, which have shades of it.
    function applyAccent(vuetifyTheme, name) {
        const { colors, logo } = accents[name];
        vuetifyTheme.themes.dark.colors.primary = colors.bright;
        vuetifyTheme.themes.light.colors.primary = colors.deep;
        document.querySelector('link[rel=icon]').href = logo;
    }

    document.addEventListener('keydown', onKeyDown);
    // Empty until the graph changes, which leaves the kept one alone until it is restored
    trame.state.watch([keys.keptDocument], (content) => content && keepGraph(content));

    trame.utils.protomantis = {
        addNode,
        addSearchedNode,
        applyAccent,
        buildSector,
        canWriteFiles,
        closeSearch,
        fitCanvas,
        fitNewGraph,
        getLogo: (name) => accents[name].logo,
        groupLibrary,
        onDragStop,
        onNodesChange,
        onWireMove,
        onWireMoveEnd,
        onWireMoveStart,
        openFile,
        openInputFile,
        openSearch,
        parseNumber,
        pickUpWire,
        readAccent: (fallback) => readChoice(accentStorageKey, Object.keys(accents), fallback),
        readTheme: (fallback) => readChoice(themeStorageKey, ['dark', 'light'], fallback),
        restoreGraph,
        saveFile,
        saveScreenshot,
        searchLibrary,
        setInput,
        startDialDrag,
        startNumberDrag,
        startResize,
        strengthenPinchZoom,
        writeAccent: (name) => writeChoice(accentStorageKey, name),
        writeTheme: (name) => writeChoice(themeStorageKey, name),
        zoomIn: () => getCanvas().zoomIn(),
        zoomOut: () => getCanvas().zoomOut(),
    };
}
