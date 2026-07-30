#!/usr/bin/env node

import http from "node:http";
import process from "node:process";

const HOST = "127.0.0.1";
const PORT = Number.parseInt(
  process.env.ZLP_WIREFRAME_INTAKE_PORT || "3847",
  10
);
const MAX_BODY_BYTES = 24 * 1024 * 1024;
const MAX_SCREENS = 24;
const PROTOCOL_VERSION = "2025-06-18";
const SUPPORTED_PROTOCOL_VERSIONS = new Set([
  "2025-06-18",
  "2024-11-05"
]);

let snapshot = null;

function writeRpc(message) {
  process.stdout.write(`${JSON.stringify(message)}\n`);
}

function rpcResult(id, result) {
  writeRpc({ jsonrpc: "2.0", id, result });
}

function rpcError(id, code, message, data) {
  writeRpc({
    jsonrpc: "2.0",
    id,
    error: { code, message, ...(data === undefined ? {} : { data }) }
  });
}

function textContent(value) {
  return {
    content: [
      {
        type: "text",
        text: typeof value === "string" ? value : JSON.stringify(value, null, 2)
      }
    ]
  };
}

function toolError(message) {
  return { ...textContent({ status: "ERROR", message }), isError: true };
}

function compactScreen(screen) {
  return {
    screenId: screen.screenId,
    nodeId: screen.nodeId,
    name: screen.name,
    width: screen.width,
    height: screen.height,
    nodeCount: screen.nodeCount,
    textCount: screen.textCount,
    hasPreview: Boolean(screen.previewPngBase64)
  };
}

function snapshotStatus() {
  return {
    status: snapshot ? "READY" : "EMPTY",
    endpoint: `http://${HOST}:${PORT}`,
    source: snapshot ? snapshot.source : null,
    screenCount: snapshot ? snapshot.screens.length : 0,
    screens: snapshot ? snapshot.screens.map(compactScreen) : [],
    privacy:
      "In-memory only. Snapshot is replaced on the next explicit Figma sync."
  };
}

function requireSnapshot() {
  if (!snapshot) {
    throw new Error(
      "Chưa có wireframe snapshot. Trong Figma, chọn section/frame rồi bấm “Sync selected wireframes to agent”."
    );
  }
  return snapshot;
}

function findScreen(screenId) {
  const current = requireSnapshot();
  const screen = current.screens.find(item => item.screenId === screenId);
  if (!screen) {
    throw new Error(
      `Không tìm thấy screenId "${screenId}". Gọi list_wireframe_screens để lấy ID hợp lệ.`
    );
  }
  return screen;
}

const tools = [
  {
    name: "wireframe_intake_status",
    description:
      "Kiểm tra Local Wireframe Intake đã nhận snapshot từ Figma hay chưa.",
    inputSchema: { type: "object", properties: {}, additionalProperties: false }
  },
  {
    name: "list_wireframe_screens",
    description:
      "Liệt kê compact metadata của các wireframe screens trong snapshot hiện tại.",
    inputSchema: { type: "object", properties: {}, additionalProperties: false }
  },
  {
    name: "get_wireframe_screen_outline",
    description:
      "Đọc hierarchy, text, layout và style hints của một wireframe screen mà không nạp PNG.",
    inputSchema: {
      type: "object",
      properties: {
        screenId: {
          type: "string",
          description: "screenId trả về từ list_wireframe_screens"
        }
      },
      required: ["screenId"],
      additionalProperties: false
    }
  },
  {
    name: "get_wireframe_screen_preview",
    description:
      "Đọc PNG preview của đúng một wireframe screen để kiểm tra thị giác.",
    inputSchema: {
      type: "object",
      properties: {
        screenId: {
          type: "string",
          description: "screenId trả về từ list_wireframe_screens"
        }
      },
      required: ["screenId"],
      additionalProperties: false
    }
  },
  {
    name: "get_wireframe_state_family",
    description:
      "Đọc compact outline của tối đa bốn screens/states trong cùng một lượt.",
    inputSchema: {
      type: "object",
      properties: {
        screenIds: {
          type: "array",
          minItems: 1,
          maxItems: 4,
          items: { type: "string" }
        }
      },
      required: ["screenIds"],
      additionalProperties: false
    }
  },
  {
    name: "clear_wireframe_snapshot",
    description:
      "Xóa snapshot wireframe đang giữ trong RAM của Local Intake.",
    inputSchema: { type: "object", properties: {}, additionalProperties: false }
  }
];

function callTool(name, args = {}) {
  switch (name) {
    case "wireframe_intake_status":
      return textContent(snapshotStatus());
    case "list_wireframe_screens": {
      const current = requireSnapshot();
      return textContent({
        source: current.source,
        screens: current.screens.map(compactScreen),
        next:
          "Chỉ gọi outline/preview cho screen hoặc state family đang audit."
      });
    }
    case "get_wireframe_screen_outline": {
      const screen = findScreen(args.screenId);
      return textContent({
        source: snapshot.source,
        screen: compactScreen(screen),
        outline: screen.outline,
        truncated: Boolean(screen.truncated)
      });
    }
    case "get_wireframe_screen_preview": {
      const screen = findScreen(args.screenId);
      if (!screen.previewPngBase64) {
        return toolError(`Screen "${args.screenId}" không có PNG preview.`);
      }
      return {
        content: [
          {
            type: "text",
            text: JSON.stringify(compactScreen(screen), null, 2)
          },
          {
            type: "image",
            data: screen.previewPngBase64,
            mimeType: "image/png"
          }
        ]
      };
    }
    case "get_wireframe_state_family": {
      if (!Array.isArray(args.screenIds) || args.screenIds.length > 4) {
        return toolError("screenIds phải có từ 1 tới 4 phần tử.");
      }
      return textContent({
        source: requireSnapshot().source,
        screens: args.screenIds.map(screenId => {
          const screen = findScreen(screenId);
          return {
            ...compactScreen(screen),
            outline: screen.outline,
            truncated: Boolean(screen.truncated)
          };
        })
      });
    }
    case "clear_wireframe_snapshot":
      snapshot = null;
      return textContent({ status: "CLEARED" });
    default:
      return toolError(`Tool không được hỗ trợ: ${String(name)}.`);
  }
}

async function handleRpc(message) {
  if (!message || message.jsonrpc !== "2.0" || typeof message.method !== "string") {
    rpcError(message?.id ?? null, -32600, "Invalid Request");
    return;
  }
  if (message.id === undefined) return;

  try {
    if (message.method === "initialize") {
      const requested = message.params?.protocolVersion;
      rpcResult(message.id, {
        protocolVersion:
          requested && SUPPORTED_PROTOCOL_VERSIONS.has(requested)
            ? requested
            : PROTOCOL_VERSION,
        capabilities: { tools: { listChanged: false } },
        serverInfo: {
          name: "zlp-local-wireframe-intake",
          version: "1.0.0"
        },
        instructions:
          "Read only the smallest relevant screen slice. Ask the PO to sync again when status is EMPTY or the Figma selection changed."
      });
      return;
    }
    if (message.method === "ping") {
      rpcResult(message.id, {});
      return;
    }
    if (message.method === "tools/list") {
      rpcResult(message.id, { tools });
      return;
    }
    if (message.method === "tools/call") {
      rpcResult(
        message.id,
        callTool(message.params?.name, message.params?.arguments || {})
      );
      return;
    }
    rpcError(message.id, -32601, "Method not found");
  } catch (error) {
    rpcResult(
      message.id,
      toolError(error && error.message ? error.message : String(error))
    );
  }
}

let stdinBuffer = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", chunk => {
  stdinBuffer += chunk;
  while (stdinBuffer.includes("\n")) {
    const newline = stdinBuffer.indexOf("\n");
    const line = stdinBuffer.slice(0, newline).trim();
    stdinBuffer = stdinBuffer.slice(newline + 1);
    if (!line) continue;
    try {
      void handleRpc(JSON.parse(line));
    } catch (error) {
      rpcError(null, -32700, "Parse error");
    }
  }
});

function allowedOrigin(request) {
  const origin = request.headers.origin;
  return (
    origin === undefined ||
    origin === "null" ||
    origin === "https://www.figma.com" ||
    origin === "https://figma.com"
  );
}

function writeJson(response, statusCode, value) {
  const body = JSON.stringify(value);
  response.writeHead(statusCode, {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
    "X-Content-Type-Options": "nosniff"
  });
  response.end(body);
}

function validateOutlineNode(node, counter) {
  if (!node || typeof node !== "object" || Array.isArray(node)) {
    throw new Error("Outline node không hợp lệ.");
  }
  counter.count += 1;
  if (counter.count > 20000) {
    throw new Error("Snapshot vượt giới hạn 20.000 outline nodes.");
  }
  if (Array.isArray(node.children)) {
    node.children.forEach(child => validateOutlineNode(child, counter));
  }
}

function validateSnapshot(value) {
  if (!value || typeof value !== "object" || value.version !== 1) {
    throw new Error("Snapshot version không hợp lệ.");
  }
  if (!value.source || typeof value.source !== "object") {
    throw new Error("Snapshot thiếu source.");
  }
  if (
    !Array.isArray(value.screens) ||
    value.screens.length < 1 ||
    value.screens.length > MAX_SCREENS
  ) {
    throw new Error(`Snapshot phải có từ 1 tới ${MAX_SCREENS} screens.`);
  }
  const seen = new Set();
  for (const screen of value.screens) {
    if (
      !screen ||
      typeof screen.screenId !== "string" ||
      !screen.screenId.trim() ||
      seen.has(screen.screenId)
    ) {
      throw new Error("Mỗi screen phải có screenId duy nhất.");
    }
    seen.add(screen.screenId);
    validateOutlineNode(screen.outline, { count: 0 });
    if (
      screen.previewPngBase64 &&
      !/^[A-Za-z0-9+/]+={0,2}$/.test(screen.previewPngBase64)
    ) {
      throw new Error(`PNG base64 không hợp lệ ở ${screen.screenId}.`);
    }
  }
}

const httpServer = http.createServer((request, response) => {
  if (!allowedOrigin(request)) {
    writeJson(response, 403, { status: "ERROR", message: "Origin bị từ chối." });
    return;
  }
  if (request.method === "OPTIONS") {
    writeJson(response, 204, {});
    return;
  }
  if (request.method === "GET" && request.url === "/status") {
    writeJson(response, 200, snapshotStatus());
    return;
  }
  if (request.method !== "POST" || request.url !== "/snapshot") {
    writeJson(response, 404, { status: "ERROR", message: "Not found" });
    return;
  }

  let size = 0;
  let tooLarge = false;
  const chunks = [];
  request.on("data", chunk => {
    size += chunk.length;
    if (size > MAX_BODY_BYTES) {
      tooLarge = true;
      return;
    }
    chunks.push(chunk);
  });
  request.on("end", () => {
    if (tooLarge) {
      writeJson(response, 413, {
        status: "ERROR",
        message: "Snapshot vượt giới hạn 24 MiB."
      });
      return;
    }
    try {
      const next = JSON.parse(Buffer.concat(chunks).toString("utf8"));
      validateSnapshot(next);
      snapshot = next;
      writeJson(response, 200, {
        status: "SYNCED",
        screenCount: snapshot.screens.length,
        source: snapshot.source
      });
    } catch (error) {
      writeJson(response, 400, {
        status: "ERROR",
        message: error && error.message ? error.message : String(error)
      });
    }
  });
});

httpServer.on("error", error => {
  process.stderr.write(
    `[zlp-local-wireframe-intake] HTTP error: ${error.message}\n`
  );
  process.exitCode = 1;
});

httpServer.listen(PORT, HOST, () => {
  process.stderr.write(
    `[zlp-local-wireframe-intake] ready at http://${HOST}:${PORT}\n`
  );
});

function shutdown() {
  httpServer.close(() => process.exit(0));
}

process.on("SIGINT", shutdown);
process.on("SIGTERM", shutdown);
process.stdin.on("end", shutdown);
process.stdout.on("error", error => {
  if (error && error.code === "EPIPE") {
    shutdown();
    return;
  }
  throw error;
});
