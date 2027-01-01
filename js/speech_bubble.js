import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const PREVIEW = 768; // longest side of the preview, in pixels
const FIELDS = [
    "text", "x", "y", "tail_x", "tail_y", "font_size", "max_text_width", "shape", "font", "padding", "direction",
];

app.registerExtension({
    name: "SpeechBubble.Placement",
    nodeCreated(node) {
        if (node.comfyClass !== "SpeechBubble") return;
        const widget = (name) => node.widgets.find((w) => w.name === name);
        const stateWidget = widget("bubbles");
        stateWidget.hidden = true;
        stateWidget.options.hidden = true;

        const root = document.createElement("div");
        root.style.cssText = "display:flex;flex-direction:column;gap:4px;width:100%;height:100%";
        const bar = document.createElement("div");
        bar.style.cssText = "display:flex;gap:6px;align-items:center;font:12px sans-serif;color:#ddd";
        const button = (label, onclick) => {
            const element = document.createElement("button");
            element.textContent = label;
            element.style.cssText = "padding:3px 10px;cursor:pointer";
            element.onclick = onclick;
            return element;
        };
        const label = document.createElement("span");
        const canvas = document.createElement("canvas");
        canvas.width = canvas.height = PREVIEW;
        canvas.style.cssText = "flex:1;min-height:0;width:100%;object-fit:contain;cursor:crosshair;touch-action:none";
        const ctx = canvas.getContext("2d");
        let source = null; // the input image of the last run
        let scale = 1; // preview pixels per image pixel
        let bubble = null;
        let boxes = []; // [left, top, right, bottom] of each bubble in preview pixels, null without text
        let busy = false;
        let stale = false;

        const automatic = () => widget("placement").value === "auto";
        // The inputs hold the selected bubble, the hidden widget holds the others.
        const state = () => JSON.parse(stateWidget.value || '{"selected":0,"others":[]}');
        function allBubbles() {
            const { selected, others } = state();
            others.splice(selected, 0, Object.fromEntries(FIELDS.map((name) => [name, widget(name).value])));
            return others;
        }
        // Where auto placement put each bubble in the last run. The inputs keep the spot that the user chose.
        const placements = () => (node.properties.bubble_placed ??= []);
        function shownBubbles() {
            return allBubbles().map((b, i) => {
                const placed = automatic() ? placements()[i] : null;
                return placed ? { ...b, ...placed, font_size: Math.min(b.font_size, placed.font_size) } : b;
            });
        }
        // Make the shown spots the chosen ones, so that editing starts from what is on screen.
        function adopt(index) {
            const placed = placements();
            const bubbles = allBubbles();
            bubbles.forEach((b, i) => {
                if (!placed[i] || (index !== undefined && i !== index)) return;
                const { font_size, ...spot } = placed[i];
                Object.assign(b, spot);
                placed[i] = { font_size };
            });
            store(bubbles, state().selected);
        }
        function store(bubbles, selected) {
            for (const name of FIELDS) widget(name).value = bubbles[selected][name];
            stateWidget.value = JSON.stringify({ selected, others: bubbles.filter((_, i) => i !== selected) });
            node.setDirtyCanvas(true, true);
        }
        function select(bubbles, selected) {
            store(bubbles, selected);
            draw();
            refresh();
        }

        const add = button("+ 말풍선 추가", () => {
            const bubbles = allBubbles();
            bubbles.push({ ...bubbles[state().selected], text: "안녕하세요!", x: 0.5, y: 0.5, tail_x: 0.5, tail_y: 0.75 });
            select(bubbles, bubbles.length - 1);
        });
        const remove = button("선택 삭제", () => {
            const bubbles = allBubbles();
            const { selected } = state();
            bubbles.splice(selected, 1);
            boxes.splice(selected, 1);
            placements().splice(selected, 1);
            select(bubbles, Math.max(0, selected - 1));
        });
        const next = button("다음 선택", () => {
            const bubbles = allBubbles();
            select(bubbles, (state().selected + 1) % bubbles.length);
        });
        bar.append(add, remove, next, label);
        root.append(bar, canvas);

        function draw() {
            const { width, height } = canvas;
            const { selected, others } = state();
            label.textContent = `${selected + 1} / ${others.length + 1}${automatic() ? " · 자동 배치" : ""}`;
            remove.disabled = next.disabled = others.length === 0;
            ctx.fillStyle = "#555";
            ctx.fillRect(0, 0, width, height);
            if (source) ctx.drawImage(source, 0, 0, width, height);
            if (bubble) ctx.drawImage(bubble, 0, 0, width, height);
            if (!source) {
                ctx.fillStyle = "#fff";
                ctx.font = "26px sans-serif";
                ctx.textAlign = "center";
                ctx.fillText("한 번 실행하면 여기에 이미지가 표시됩니다", width / 2, height - 30);
            }
            const box = boxes[selected];
            if (box && others.length) {
                ctx.setLineDash([10, 6]);
                ctx.lineWidth = 3;
                ctx.strokeStyle = "#29f";
                ctx.strokeRect(box[0], box[1], box[2] - box[0], box[3] - box[1]);
                ctx.setLineDash([]);
            }
            if (widget("shape").value === "round") {
                ctx.beginPath();
                const { tail_x, tail_y } = shownBubbles()[selected];
                ctx.arc(tail_x * width, tail_y * height, 12, 0, 2 * Math.PI);
                ctx.fillStyle = "#f33";
                ctx.fill();
            }
        }

        // One request at a time. Changes made meanwhile are sent when it returns.
        async function refresh() {
            stale = true;
            if (busy) return;
            busy = true;
            try {
                while (stale) {
                    stale = false;
                    const bubbles = shownBubbles();
                    for (const b of bubbles) b.font_size = Math.max(1, b.font_size * scale);
                    const response = await api.fetchApi("/speech_bubble/preview", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({
                            width: canvas.width, height: canvas.height, seed: widget("seed").value, bubbles,
                        }),
                    });
                    if (!response.ok) throw new Error(await response.text());
                    const image = await createImageBitmap(await response.blob());
                    if (stale && bubbles.length !== state().others.length + 1) continue; // a bubble came or went
                    bubble = image;
                    boxes = JSON.parse(response.headers.get("X-Bubble-Boxes"));
                    draw();
                }
            } catch (error) {
                console.error("SpeechBubble preview:", error);
            } finally {
                busy = false;
            }
        }

        function loadSource(file) {
            const image = new Image();
            image.onload = () => {
                source = image;
                scale = Math.min(1, PREVIEW / Math.max(image.naturalWidth, image.naturalHeight));
                canvas.width = Math.round(image.naturalWidth * scale);
                canvas.height = Math.round(image.naturalHeight * scale);
                draw();
                refresh();
            };
            image.src = api.apiURL(`/view?${new URLSearchParams(file)}`);
        }

        // Pointer position as fractions of the image.
        function pointerPosition(event) {
            const rect = canvas.getBoundingClientRect();
            const fit = Math.min(rect.width / canvas.width, rect.height / canvas.height);
            const fraction = (offset, size, length) => (offset - (size - length * fit) / 2) / (length * fit);
            return [
                fraction(event.clientX - rect.left, rect.width, canvas.width),
                fraction(event.clientY - rect.top, rect.height, canvas.height),
            ];
        }

        let drag = null; // { prefix: "" for the bubble or "tail_" for the tail tip, dx, dy: grab offset }
        function move(event) {
            if (!drag) return;
            event.stopPropagation();
            const [x, y] = pointerPosition(event);
            if (automatic()) adopt(state().selected);
            const place = (value) => Math.round(Math.min(Math.max(value, 0), 1) * 100) / 100;
            widget(`${drag.prefix}x`).value = place(x + drag.dx);
            widget(`${drag.prefix}y`).value = place(y + drag.dy);
            node.setDirtyCanvas(true, true);
            draw();
            refresh();
        }
        canvas.addEventListener("pointerdown", (event) => {
            if (event.button !== 0) return;
            event.stopPropagation();
            canvas.setPointerCapture(event.pointerId);
            const [x, y] = pointerPosition(event);
            const onTail = Math.hypot(x - widget("tail_x").value, y - widget("tail_y").value) < 0.04;
            if (widget("shape").value === "round" && onTail && !automatic()) {
                drag = { prefix: "tail_", dx: 0, dy: 0 };
                return;
            }
            const px = x * canvas.width;
            const py = y * canvas.height;
            const hit = (box) => box && px >= box[0] && px <= box[2] && py >= box[1] && py <= box[3];
            const { selected } = state();
            const index = hit(boxes[selected]) ? selected : boxes.findLastIndex(hit); // the last one is on top
            if (index < 0) {
                // Empty space: the selected bubble jumps there.
                drag = { prefix: "", dx: 0, dy: 0 };
                move(event);
                return;
            }
            if (index !== selected) select(allBubbles(), index);
            const [left, top, right, bottom] = boxes[index];
            drag = { prefix: "", dx: (left + right) / 2 / canvas.width - x, dy: (top + bottom) / 2 / canvas.height - y };
        });
        canvas.addEventListener("pointermove", move);
        for (const type of ["pointerup", "pointercancel"]) canvas.addEventListener(type, () => (drag = null));

        for (const w of [...node.widgets]) {
            const callback = w.callback;
            w.callback = function (...args) {
                const result = callback?.apply(this, args);
                if (w.name === "placement" && !automatic()) adopt();
                if (automatic() && (w.name === "x" || w.name === "y")) {
                    const typed = w.value;
                    adopt(state().selected);
                    w.value = typed;
                }
                draw();
                refresh();
                return result;
            };
        }

        const onExecuted = node.onExecuted;
        node.onExecuted = function (output) {
            onExecuted?.apply(this, arguments);
            if (!output?.bubble_source) return;
            node.properties.bubble_source = output.bubble_source[0]; // survives switching workflow tabs
            const placed = output.bubble_placed;
            node.properties.bubble_placed = placed?.length === state().others.length + 1 ? placed.map((p) => ({ ...p })) : [];
            loadSource(output.bubble_source[0]);
        };
        const onConfigure = node.onConfigure;
        node.onConfigure = function () {
            onConfigure?.apply(this, arguments);
            // Workflows saved before the font input existed hold an empty value in its place.
            widget("font").value ||= "Malgun Gothic Bold";
            if (node.properties.bubble_source) loadSource(node.properties.bubble_source);
            draw();
            refresh();
        };

        const preview = node.addDOMWidget("preview", "bubble_placement", root, {
            serialize: false,
            getMinHeight: () => 390,
        });
        preview.serialize = false; // keep it out of the saved widget values
        draw();
        refresh();
    },
});
