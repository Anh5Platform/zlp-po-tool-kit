#!/usr/bin/env node

import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import process from "node:process";

const HOST = "127.0.0.1";
const PORT = Number.parseInt(
  process.env.ZLP_WIREFRAME_INTAKE_PORT || "3847",
  10
);
const MAX_BODY_BYTES = 24 * 1024 * 1024;
const MAX_CATALOG_BYTES = 96 * 1024 * 1024;
const MAX_SCREENS = 24;
const PROTOCOL_VERSION = "2025-06-18";
const SUPPORTED_PROTOCOL_VERSIONS = new Set([
  "2025-06-18",
  "2024-11-05"
]);
const HTTP_ONLY = process.argv.includes("--http-only");
const stateArgument = process.argv.indexOf("--state-dir");
const STATE_DIR = path.resolve(
  stateArgument >= 0 && process.argv[stateArgument + 1]
    ? process.argv[stateArgument + 1]
    : process.env.ZLP_UIUX_STATE_DIR || ".zlp-uiux-state"
);
const CATALOG_PATH = path.join(STATE_DIR, "po-kit-catalog.json");
const OPTION_SPEC_PATH = path.join(STATE_DIR, "pending-option-spec.json");

let snapshot = null;
let catalog = null;

function loadCatalog() {
  try {
    const value = JSON.parse(fs.readFileSync(CATALOG_PATH, "utf8"));
    validateCatalog(value);
    catalog = value;
  } catch (error) {
    if (error && error.code !== "ENOENT") {
      process.stderr.write(
        `[zlp-local-wireframe-intake] catalog ignored: ${error.message}\n`
      );
    }
  }
}

function saveCatalog(value) {
  fs.mkdirSync(STATE_DIR, { recursive: true });
  const temporary = `${CATALOG_PATH}.tmp-${process.pid}`;
  fs.writeFileSync(temporary, `${JSON.stringify(value, null, 2)}\n`, "utf8");
  fs.renameSync(temporary, CATALOG_PATH);
}

function validateOptionSpec(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error("Option spec phải là JSON object.");
  }
  if (value.version !== 2 || typeof value.project !== "string") {
    throw new Error("Option spec cần version=2 và project.");
  }
  if (!Array.isArray(value.screenGroups) || value.screenGroups.length === 0) {
    throw new Error("Option spec cần ít nhất một screen group.");
  }
}

function saveOptionSpec(value) {
  validateOptionSpec(value);
  fs.mkdirSync(STATE_DIR, { recursive: true });
  const temporary = `${OPTION_SPEC_PATH}.tmp-${process.pid}`;
  fs.writeFileSync(temporary, `${JSON.stringify(value, null, 2)}\n`, "utf8");
  fs.renameSync(temporary, OPTION_SPEC_PATH);
}

function loadOptionSpec() {
  try {
    const value = JSON.parse(fs.readFileSync(OPTION_SPEC_PATH, "utf8"));
    validateOptionSpec(value);
    return value;
  } catch (error) {
    if (error && error.code === "ENOENT") return null;
    throw error;
  }
}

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

function installationStatus() {
  const fontAudit = catalog?.fontAudit || {
    status: "NOT_SCANNED",
    required: [],
    missing: []
  };
  const starterAudit = catalog?.starterAudit || {
    status: "NOT_SCANNED",
    pageCount: null,
    maxPages: 3,
    requiredPages: [
      "00 — PO KIT",
      "01 — OPTIONS",
      "02 — CANONICAL & PROTOTYPE"
    ],
    missingPages: [],
    extraPages: []
  };
  const ahaDemo = catalog?.ahaDemo || {
    status: "REQUIRED",
    completedAt: null
  };
  const foundationReady =
    Boolean(catalog) &&
    fontAudit.status === "READY" &&
    starterAudit.status === "READY";
  const ready = foundationReady && ahaDemo.status === "COMPLETED";
  return {
    status: ready
      ? "READY"
      : foundationReady
        ? "AHA_REQUIRED"
        : "SETUP_REQUIRED",
    kit: catalog
      ? {
          fileName: catalog.fileName,
          version: catalog.kitVersion,
          generatedAt: catalog.generatedAt
        }
      : null,
    catalog: catalog
      ? {
          componentSets: catalog.componentSets.length,
          components: catalog.components.length,
          textStyles: catalog.textStyles.length,
          paintStyles: catalog.paintStyles.length
        }
      : null,
    fontAudit,
    starterAudit,
    ahaDemo,
    next: ready
      ? "Cài đặt hoàn tất. Agent có thể bắt đầu hỏi thông tin project."
      : foundationReady
        ? "Trong Bridge, bấm Hoàn tất cài đặt để chạy Aha demo."
      : catalog && starterAudit.status !== "READY"
        ? "PO Kit chưa đạt cấu trúc Figma Starter 3-page. Dùng release kit đã được maintainer chuẩn hóa."
        : catalog
          ? "Font audit chưa READY. Cài font còn thiếu, mở lại Figma và bấm Hoàn tất cài đặt."
        : "Mở PO Prototype Kit trong Figma, chạy ZaloPay PO UIUX Bridge và bấm Hoàn tất cài đặt."
  };
}

function compactCatalogItem(kind, item) {
  return {
    kind,
    name: item.name,
    ...(item.ref ? { ref: item.ref } : {}),
    ...(item.path ? { path: item.path } : {}),
    ...(item.textSlots ? { textSlots: item.textSlots } : {}),
    ...(item.componentProperties
      ? { componentProperties: item.componentProperties }
      : {})
  };
}

function searchCatalog(queries, limit) {
  if (!catalog) {
    throw new Error(
      "PO Kit catalog chưa sẵn sàng. Hoàn tất installation gate trước."
    );
  }
  const terms = queries.map(value => value.trim().toLowerCase()).filter(Boolean);
  const inventory = [
    ...catalog.componentSets.map(item =>
      compactCatalogItem("componentSet", item)
    ),
    ...catalog.components.map(item => compactCatalogItem("component", item)),
    ...catalog.textStyles.map(item => compactCatalogItem("textStyle", item)),
    ...catalog.paintStyles.map(item => compactCatalogItem("paintStyle", item)),
    ...catalog.effectStyles.map(item => compactCatalogItem("effectStyle", item)),
    ...catalog.gridStyles.map(item => compactCatalogItem("gridStyle", item))
  ];
  return inventory
    .map(item => {
      const haystack = JSON.stringify(item).toLowerCase();
      const score = terms.reduce(
        (total, term) => total + (haystack.includes(term) ? 1 : 0),
        0
      );
      return { item, score };
    })
    .filter(result => result.score > 0)
    .sort(
      (a, b) =>
        b.score - a.score ||
        a.item.name.localeCompare(b.item.name)
    )
    .slice(0, limit)
    .map(result => result.item);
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
    name: "uiux_installation_status",
    description:
      "Installation gate bắt buộc. Gọi trước mọi câu hỏi hoặc thao tác project; chỉ bắt đầu project khi status là READY.",
    inputSchema: { type: "object", properties: {}, additionalProperties: false }
  },
  {
    name: "search_po_kit_catalog",
    description:
      "Tìm compact component/style records trong PO Prototype Kit local; không nạp toàn bộ catalog vào context.",
    inputSchema: {
      type: "object",
      properties: {
        queries: {
          type: "array",
          minItems: 1,
          maxItems: 5,
          items: { type: "string", minLength: 1 }
        },
        limit: { type: "integer", minimum: 1, maximum: 30, default: 12 }
      },
      required: ["queries"],
      additionalProperties: false
    }
  },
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
    case "uiux_installation_status":
      return textContent(installationStatus());
    case "search_po_kit_catalog": {
      if (
        !Array.isArray(args.queries) ||
        args.queries.length < 1 ||
        args.queries.length > 5
      ) {
        return toolError("queries phải có từ 1 tới 5 chuỗi tìm kiếm.");
      }
      const limit = Number.isInteger(args.limit)
        ? Math.min(30, Math.max(1, args.limit))
        : 12;
      return textContent({
        queries: args.queries,
        results: searchCatalog(args.queries, limit),
        limit
      });
    }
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
          version: "1.1.0"
        },
        instructions:
          "Call uiux_installation_status first. Do not begin a product project until it returns READY. Read only the smallest relevant catalog or screen slice."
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
if (!HTTP_ONLY) {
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
}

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
    "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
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

function validateCatalog(value) {
  if (!value || typeof value !== "object" || value.catalogVersion !== 2) {
    throw new Error("Catalog version không hợp lệ.");
  }
  for (const key of [
    "componentSets",
    "components",
    "textStyles",
    "paintStyles",
    "effectStyles",
    "gridStyles"
  ]) {
    if (!Array.isArray(value[key])) {
      throw new Error(`Catalog thiếu array ${key}.`);
    }
  }
  if (
    !value.fontAudit ||
    !["READY", "MISSING"].includes(value.fontAudit.status) ||
    !Array.isArray(value.fontAudit.required) ||
    !Array.isArray(value.fontAudit.missing)
  ) {
    throw new Error("Catalog thiếu fontAudit hợp lệ.");
  }
  if (
    !value.starterAudit ||
    !["READY", "MIGRATION_REQUIRED"].includes(value.starterAudit.status) ||
    !Array.isArray(value.starterAudit.requiredPages) ||
    !Array.isArray(value.starterAudit.missingPages) ||
    !Array.isArray(value.starterAudit.extraPages)
  ) {
    throw new Error("Catalog thiếu starterAudit hợp lệ.");
  }
  if (
    !value.ahaDemo ||
    !["REQUIRED", "COMPLETED"].includes(value.ahaDemo.status)
  ) {
    throw new Error("Catalog thiếu ahaDemo status hợp lệ.");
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
    writeJson(response, 200, {
      ...snapshotStatus(),
      installation: installationStatus()
    });
    return;
  }
  if (request.method === "GET" && request.url === "/option-spec") {
    try {
      const value = loadOptionSpec();
      if (!value) {
        writeJson(response, 404, {
          status: "EMPTY",
          message: "Chưa có design batch đang chờ."
        });
      } else {
        writeJson(response, 200, value);
      }
    } catch (error) {
      writeJson(response, 500, {
        status: "ERROR",
        message: error && error.message ? error.message : String(error)
      });
    }
    return;
  }
  if (request.method === "DELETE" && request.url === "/option-spec") {
    try {
      fs.rmSync(OPTION_SPEC_PATH, { force: true });
      writeJson(response, 200, { status: "CLEARED" });
    } catch (error) {
      writeJson(response, 500, {
        status: "ERROR",
        message: error && error.message ? error.message : String(error)
      });
    }
    return;
  }
  const isSnapshot = request.method === "POST" && request.url === "/snapshot";
  const isCatalog = request.method === "POST" && request.url === "/catalog";
  const isOptionSpec =
    request.method === "POST" && request.url === "/option-spec";
  if (!isSnapshot && !isCatalog && !isOptionSpec) {
    writeJson(response, 404, { status: "ERROR", message: "Not found" });
    return;
  }

  let size = 0;
  let tooLarge = false;
  const chunks = [];
  const bodyLimit = isCatalog ? MAX_CATALOG_BYTES : MAX_BODY_BYTES;
  request.on("data", chunk => {
    size += chunk.length;
    if (size > bodyLimit) {
      tooLarge = true;
      return;
    }
    chunks.push(chunk);
  });
  request.on("end", () => {
    if (tooLarge) {
      writeJson(response, 413, {
        status: "ERROR",
        message: isCatalog
          ? "Catalog vượt giới hạn 96 MiB."
          : "Snapshot vượt giới hạn 24 MiB."
      });
      return;
    }
    try {
      const next = JSON.parse(Buffer.concat(chunks).toString("utf8"));
      if (isCatalog) {
        validateCatalog(next);
        saveCatalog(next);
        catalog = next;
        writeJson(response, 200, {
          status: "CATALOG_SYNCED",
          installation: installationStatus()
        });
      } else if (isOptionSpec) {
        saveOptionSpec(next);
        writeJson(response, 200, {
          status: "OPTION_SPEC_QUEUED",
          project: next.project,
          screenCount: next.screenGroups.length
        });
      } else {
        validateSnapshot(next);
        snapshot = next;
        writeJson(response, 200, {
          status: "SYNCED",
          screenCount: snapshot.screens.length,
          source: snapshot.source
        });
      }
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

loadCatalog();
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
if (!HTTP_ONLY) {
  process.stdin.on("end", shutdown);
  process.stdout.on("error", error => {
    if (error && error.code === "EPIPE") {
      shutdown();
      return;
    }
    throw error;
  });
}
