import { readFileSync } from "node:fs";
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";

const tool = JSON.parse(readFileSync(new URL("./tool.json", import.meta.url), "utf8"));
const schedule = JSON.parse(readFileSync(new URL("./schedule.json", import.meta.url), "utf8"));

export default function (pi: ExtensionAPI) {
    pi.registerTool({
        name: tool.name,
        label: "Program game jamu",
        description: tool.description,
        parameters: Type.Unsafe<{ id: string }>(tool.parameters),
        async execute(_callId, { id }) {
            if (!Object.hasOwn(schedule, id)) {
                throw new Error("Unknown event ID.");
            }
            return {
                content: [{ type: "text", text: JSON.stringify(schedule[id]) }],
                details: schedule[id],
            };
        },
    });
}
