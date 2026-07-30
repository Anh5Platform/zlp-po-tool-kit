const PLUGIN_NAME = "ZaloPay PO UIUX Bridge";
const SPEC_VERSION = 2;
const MAX_SCREEN_GROUPS = 50;
const MAX_OPTIONS_PER_SCREEN = 3;
const MAX_NODES = 1500;
const KIT_NAMESPACE = "zalopay_po_kit";
const KIT_VERSION_KEY = "version";
const CATALOG_VERSION = 2;
const CACHE_SCHEMA_VERSION = 4;
const CACHE_PREFIX = "zlp-po-kit-catalog:";
const DOCUMENT_ID_KEY = "bridge-document-id";
const OPTION_ROLE_KEY = "bridge-role";
const OPTION_ROLE = "option";
const CANONICAL_ROLE = "canonical";
const MAX_WIREFRAME_SCREENS = 24;
const MAX_WIREFRAME_NODES_PER_SCREEN = 4000;
const MAX_WIREFRAME_DEPTH = 16;
const ALLOWED_NODE_TYPES = new Set(["container", "instance", "text", "spacer"]);
const ALLOWED_LAYOUT_MODES = new Set(["VERTICAL", "HORIZONTAL", "NONE"]);
const ALLOWED_SIZING = new Set(["FIXED", "HUG", "FILL"]);
const COMMON_LAYOUT_KEYS = [
  "type",
  "name",
  "width",
  "height",
  "horizontalSizing",
  "verticalSizing",
  "alignSelf"
];

figma.showUI(__html__, {
  width: 600,
  height: 760,
  themeColors: true
});

function send(type, payload) {
  figma.ui.postMessage({ type, payload });
}

function fail(message, details) {
  const error = new Error(message);
  error.details = details;
  throw error;
}

function asObject(value, field) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    fail(`${field} phải là object.`);
  }
  return value;
}

function assertOnlyKeys(value, allowed, field) {
  const allowedSet = new Set(allowed);
  const unknown = Object.keys(value).filter(key => !allowedSet.has(key));
  if (unknown.length) {
    fail(`${field} có field không được hỗ trợ.`, unknown.sort());
  }
}

function cleanString(value, field, allowEmpty = false) {
  if (typeof value !== "string") {
    fail(`${field} phải là chuỗi.`);
  }
  if (!allowEmpty && !value.trim()) {
    fail(`${field} không được để trống.`);
  }
  return value;
}

function finitePositive(value, field) {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) {
    fail(`${field} phải là số lớn hơn 0.`);
  }
}

function finiteNonNegative(value, field) {
  if (typeof value !== "number" || !Number.isFinite(value) || value < 0) {
    fail(`${field} phải là số không âm.`);
  }
}

function enumValue(value, allowed, field, fallback) {
  if (value === undefined) return fallback;
  if (!allowed.has(value)) {
    fail(`${field} không hợp lệ: ${String(value)}.`);
  }
  return value;
}

function validateSizing(node, field) {
  if (node.width !== undefined) finitePositive(node.width, `${field}.width`);
  if (node.height !== undefined) finitePositive(node.height, `${field}.height`);
  enumValue(node.horizontalSizing, ALLOWED_SIZING, `${field}.horizontalSizing`);
  enumValue(node.verticalSizing, ALLOWED_SIZING, `${field}.verticalSizing`);
  if (
    node.alignSelf !== undefined &&
    node.alignSelf !== "INHERIT" &&
    node.alignSelf !== "STRETCH"
  ) {
    fail(`${field}.alignSelf phải là INHERIT hoặc STRETCH.`);
  }
}

function validateNodeShape(node, field, counter) {
  asObject(node, field);
  if (!ALLOWED_NODE_TYPES.has(node.type)) {
    fail(`${field}.type không được hỗ trợ: ${String(node.type)}.`);
  }
  counter.count += 1;
  if (counter.count > MAX_NODES) {
    fail(`Spec vượt giới hạn ${MAX_NODES} nodes.`);
  }
  validateSizing(node, field);

  if (node.type === "container") {
    assertOnlyKeys(
      node,
      [
        ...COMMON_LAYOUT_KEYS,
        "layoutMode",
        "gap",
        "padding",
        "primaryAxisAlign",
        "counterAxisAlign",
        "clipContent",
        "children"
      ],
      field
    );
    enumValue(
      node.layoutMode,
      ALLOWED_LAYOUT_MODES,
      `${field}.layoutMode`,
      "VERTICAL"
    );
    if (node.gap !== undefined) finiteNonNegative(node.gap, `${field}.gap`);
    if (node.padding !== undefined) {
      if (!Array.isArray(node.padding) || node.padding.length !== 4) {
        fail(`${field}.padding phải là [top, right, bottom, left].`);
      }
      node.padding.forEach((value, index) =>
        finiteNonNegative(value, `${field}.padding[${index}]`)
      );
    }
    if (!Array.isArray(node.children)) {
      fail(`${field}.children phải là array.`);
    }
    node.children.forEach((child, index) =>
      validateNodeShape(child, `${field}.children[${index}]`, counter)
    );
  }

  if (node.type === "instance") {
    assertOnlyKeys(
      node,
      [...COMMON_LAYOUT_KEYS, "component", "properties", "textOverrides"],
      field
    );
    cleanString(node.component, `${field}.component`);
    if (
      node.properties !== undefined &&
      (!node.properties ||
        typeof node.properties !== "object" ||
        Array.isArray(node.properties))
    ) {
      fail(`${field}.properties phải là object.`);
    }
    if (node.textOverrides !== undefined) {
      asObject(node.textOverrides, `${field}.textOverrides`);
      for (const [selector, characters] of Object.entries(node.textOverrides)) {
        cleanString(selector, `${field}.textOverrides selector`);
        cleanString(characters, `${field}.textOverrides.${selector}`, true);
      }
    }
  }

  if (node.type === "text") {
    assertOnlyKeys(
      node,
      [
        ...COMMON_LAYOUT_KEYS,
        "textStyle",
        "characters",
        "fillStyle",
        "textAlign"
      ],
      field
    );
    cleanString(node.textStyle, `${field}.textStyle`);
    cleanString(node.characters, `${field}.characters`, true);
    if (node.fillStyle !== undefined) {
      cleanString(node.fillStyle, `${field}.fillStyle`);
    }
    if (
      node.textAlign !== undefined &&
      !["LEFT", "CENTER", "RIGHT", "JUSTIFIED"].includes(node.textAlign)
    ) {
      fail(`${field}.textAlign không hợp lệ.`);
    }
  }

  if (node.type === "spacer") {
    assertOnlyKeys(node, COMMON_LAYOUT_KEYS, field);
    finitePositive(node.height, `${field}.height`);
  }
}

function validateSpecShape(spec) {
  asObject(spec, "spec");
  assertOnlyKeys(
    spec,
    [
      "version",
      "project",
      "kitVersion",
      "screenGroups",
      "entryScreenId",
      "prototype"
    ],
    "spec"
  );
  if (spec.version !== SPEC_VERSION) {
    fail(`Chỉ hỗ trợ spec version ${SPEC_VERSION}.`);
  }
  cleanString(spec.project, "spec.project");
  cleanString(spec.kitVersion, "spec.kitVersion");
  if (
    !Array.isArray(spec.screenGroups) ||
    spec.screenGroups.length === 0 ||
    spec.screenGroups.length > MAX_SCREEN_GROUPS
  ) {
    fail(`spec.screenGroups phải có 1–${MAX_SCREEN_GROUPS} phần tử.`);
  }

  const screenIds = new Set();
  const counter = { count: 0 };
  spec.screenGroups.forEach((group, groupIndex) => {
    const field = `screenGroups[${groupIndex}]`;
    asObject(group, field);
    assertOnlyKeys(group, ["screenId", "screenName", "options"], field);
    const screenId = cleanString(group.screenId, `${field}.screenId`).trim();
    if (screenIds.has(screenId)) fail(`${field}.screenId bị trùng: ${screenId}.`);
    screenIds.add(screenId);
    cleanString(group.screenName, `${field}.screenName`);
    if (
      !Array.isArray(group.options) ||
      group.options.length < 2 ||
      group.options.length > MAX_OPTIONS_PER_SCREEN
    ) {
      fail(`${field}.options phải có 2–${MAX_OPTIONS_PER_SCREEN} options.`);
    }
    const optionIds = new Set();
    group.options.forEach((option, optionIndex) => {
      const optionField = `${field}.options[${optionIndex}]`;
      asObject(option, optionField);
      assertOnlyKeys(
        option,
        [
          "optionId",
          "direction",
          "width",
          "height",
          "backgroundStyle",
          "children"
        ],
        optionField
      );
      const optionId = cleanString(option.optionId, `${optionField}.optionId`).trim();
      if (optionIds.has(optionId)) {
        fail(`${optionField}.optionId bị trùng: ${optionId}.`);
      }
      optionIds.add(optionId);
      cleanString(option.direction, `${optionField}.direction`);
      finitePositive(option.width, `${optionField}.width`);
      finitePositive(option.height, `${optionField}.height`);
      if (option.backgroundStyle !== undefined) {
        cleanString(option.backgroundStyle, `${optionField}.backgroundStyle`);
      }
      if (!Array.isArray(option.children)) {
        fail(`${optionField}.children phải là array.`);
      }
      option.children.forEach((node, nodeIndex) =>
        validateNodeShape(node, `${optionField}.children[${nodeIndex}]`, counter)
      );
    });
  });
  if (spec.entryScreenId !== undefined) {
    cleanString(spec.entryScreenId, "spec.entryScreenId");
    if (!screenIds.has(spec.entryScreenId)) {
      fail(`spec.entryScreenId không tồn tại: ${spec.entryScreenId}.`);
    }
  }
  if (spec.prototype !== undefined) {
    if (!Array.isArray(spec.prototype)) {
      fail("spec.prototype phải là array.");
    }
    spec.prototype.forEach((edge, edgeIndex) => {
      const field = `prototype[${edgeIndex}]`;
      asObject(edge, field);
      assertOnlyKeys(
        edge,
        [
          "fromScreenId",
          "triggerNodeName",
          "trigger",
          "timeout",
          "action",
          "toScreenId",
          "url",
          "transition",
          "duration"
        ],
        field
      );
      cleanString(edge.fromScreenId, `${field}.fromScreenId`);
      cleanString(edge.triggerNodeName, `${field}.triggerNodeName`);
      if (!screenIds.has(edge.fromScreenId)) {
        fail(`${field}.fromScreenId không tồn tại: ${edge.fromScreenId}.`);
      }
      if (!["ON_CLICK", "AFTER_TIMEOUT"].includes(edge.trigger)) {
        fail(`${field}.trigger không hợp lệ.`);
      }
      if (edge.trigger === "AFTER_TIMEOUT") {
        finiteNonNegative(edge.timeout, `${field}.timeout`);
      }
      if (!["NAVIGATE", "OVERLAY", "BACK", "CLOSE", "URL"].includes(edge.action)) {
        fail(`${field}.action không hợp lệ.`);
      }
      if (["NAVIGATE", "OVERLAY"].includes(edge.action)) {
        cleanString(edge.toScreenId, `${field}.toScreenId`);
        if (!screenIds.has(edge.toScreenId)) {
          fail(`${field}.toScreenId không tồn tại: ${edge.toScreenId}.`);
        }
      }
      if (edge.action === "URL") {
        const url = cleanString(edge.url, `${field}.url`);
        if (!url.startsWith("https://")) {
          fail(`${field}.url phải là HTTPS URL đã được approve.`);
        }
      }
      if (
        edge.transition !== undefined &&
        !["NONE", "DISSOLVE", "SMART_ANIMATE"].includes(edge.transition)
      ) {
        fail(`${field}.transition không hợp lệ.`);
      }
      if (edge.duration !== undefined) {
        finiteNonNegative(edge.duration, `${field}.duration`);
        if (edge.duration > 5) fail(`${field}.duration tối đa 5 giây.`);
      }
    });
  }
  return counter.count;
}

function exactUniqueMap(items, kind) {
  const map = new Map();
  const duplicates = new Set();
  for (const item of items) {
    if (map.has(item.name)) duplicates.add(item.name);
    else map.set(item.name, item);
  }
  if (duplicates.size) {
    fail(
      `${kind} có tên trùng, không thể resolve an toàn.`,
      [...duplicates].sort()
    );
  }
  return map;
}

function groupedByName(items) {
  const groups = new Map();
  for (const item of items) {
    const group = groups.get(item.name) || [];
    group.push(item);
    groups.set(item.name, group);
  }
  return groups;
}

function uniqueOnlyMap(groups) {
  return new Map(
    [...groups.entries()]
      .filter(([, items]) => items.length === 1)
      .map(([name, items]) => [name, items[0]])
  );
}

async function buildCatalogIndex() {
  await figma.loadAllPagesAsync();
  const [
    textStyles,
    paintStyles,
    effectStyles,
    gridStyles
  ] = await Promise.all([
    figma.getLocalTextStylesAsync(),
    figma.getLocalPaintStylesAsync(),
    figma.getLocalEffectStylesAsync(),
    figma.getLocalGridStylesAsync()
  ]);
  const components = figma.root
    .findAllWithCriteria({ types: ["COMPONENT"] })
    .filter(component => component.remote !== true);
  const componentSets = figma.root
    .findAllWithCriteria({ types: ["COMPONENT_SET"] })
    .filter(componentSet => componentSet.remote !== true);
  const standaloneComponents = components.filter(
    component => !component.parent || component.parent.type !== "COMPONENT_SET"
  );
  const componentGroups = groupedByName([
    ...standaloneComponents,
    ...componentSets
  ]);
  const textStyleGroups = groupedByName(textStyles);
  const paintStyleGroups = groupedByName(paintStyles);
  const componentSetMap = new Map(
    [...componentGroups.entries()]
      .filter(([, items]) => items.length === 1 && items[0].type === "COMPONENT_SET")
      .map(([name, items]) => [name, items[0]])
  );
  const standaloneComponentMap = new Map(
    [...componentGroups.entries()]
      .filter(([, items]) => items.length === 1 && items[0].type === "COMPONENT")
      .map(([name, items]) => [name, items[0]])
  );
  return {
    components,
    componentSets,
    standaloneComponents,
    textStyles,
    paintStyles,
    effectStyles,
    gridStyles,
    standaloneComponentMap,
    componentSetMap,
    textStyleMap: uniqueOnlyMap(textStyleGroups),
    paintStyleMap: uniqueOnlyMap(paintStyleGroups),
    duplicateNames: {
      components: new Set(
        [...componentGroups.entries()]
          .filter(([, items]) => items.length > 1)
          .map(([name]) => name)
      ),
      textStyles: new Set(
        [...textStyleGroups.entries()]
          .filter(([, items]) => items.length > 1)
          .map(([name]) => name)
      ),
      paintStyles: new Set(
        [...paintStyleGroups.entries()]
          .filter(([, items]) => items.length > 1)
          .map(([name]) => name)
      )
    }
  };
}

function sortedObject(value) {
  return Object.fromEntries(
    Object.entries(value || {}).sort(([a], [b]) => a.localeCompare(b))
  );
}

function componentProperties(node) {
  return Object.fromEntries(
    Object.entries(node.componentPropertyDefinitions || {})
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([name, definition]) => [
        name,
        {
          type: definition.type,
          defaultValue: definition.defaultValue,
          ...(Array.isArray(definition.variantOptions)
            ? { variantOptions: [...definition.variantOptions] }
            : {})
        }
      ])
  );
}

function documentId() {
  let value = figma.root.getPluginData(DOCUMENT_ID_KEY);
  if (!value) {
    value =
      `${Date.now().toString(36)}-` +
      Math.random().toString(36).slice(2, 12);
    figma.root.setPluginData(DOCUMENT_ID_KEY, value);
  }
  return value;
}

function nodePath(node) {
  const names = [];
  let current = node;
  while (current && current.type !== "DOCUMENT") {
    if (current.name) names.push(current.name);
    current = current.parent;
  }
  return names.reverse().join(" / ");
}

function relativeNodePath(root, node) {
  const segments = [];
  let current = node;
  while (current && current !== root) {
    const parent = current.parent;
    let segment = current.name || current.type;
    if (parent && "children" in parent) {
      const peers = parent.children.filter(
        child => child.name === current.name && child.type === current.type
      );
      if (peers.length > 1) segment += `[${peers.indexOf(current)}]`;
    }
    segments.push(segment);
    current = parent;
  }
  return segments.reverse().join(" / ");
}

function textSlotPaths(component) {
  if (!component) return [];
  return component
    .findAllWithCriteria({ types: ["TEXT"] })
    .map(node => relativeNodePath(component, node))
    .sort((a, b) => a.localeCompare(b));
}

function assetRef(kind, id) {
  return `${kind}:${id}`;
}

function cacheKey() {
  return `${CACHE_PREFIX}${documentId()}`;
}

function catalogRecord(index, scanDurationMs) {
  const kitVersion =
    figma.root.getSharedPluginData(KIT_NAMESPACE, KIT_VERSION_KEY) || "UNSTAMPED";
  return {
    cacheSchemaVersion: CACHE_SCHEMA_VERSION,
    catalogVersion: CATALOG_VERSION,
    documentId: documentId(),
    kitVersion,
    fileName: figma.root.name,
    generatedAt: new Date().toISOString(),
    componentSets: [...index.componentSets]
      .sort((a, b) => a.name.localeCompare(b.name))
      .map(set => ({
        name: set.name,
        id: set.id,
        ref: assetRef("componentSet", set.id),
        path: nodePath(set),
        ambiguous: index.duplicateNames.components.has(set.name),
        textSlots: textSlotPaths(set.defaultVariant),
        componentProperties: componentProperties(set)
      })),
    components: [...index.standaloneComponents]
      .sort((a, b) => a.name.localeCompare(b.name))
      .map(component => ({
        name: component.name,
        id: component.id,
        ref: assetRef("component", component.id),
        path: nodePath(component),
        ambiguous: index.duplicateNames.components.has(component.name),
        textSlots: textSlotPaths(component),
        componentProperties: componentProperties(component)
      })),
    textStyles: [...index.textStyles]
      .sort((a, b) => a.name.localeCompare(b.name))
      .map(style => ({
        name: style.name,
        id: style.id,
        ref: assetRef("textStyle", style.id),
        ambiguous: index.duplicateNames.textStyles.has(style.name)
      })),
    paintStyles: [...index.paintStyles]
      .sort((a, b) => a.name.localeCompare(b.name))
      .map(style => ({
        name: style.name,
        id: style.id,
        ref: assetRef("paintStyle", style.id),
        ambiguous: index.duplicateNames.paintStyles.has(style.name)
      })),
    effectStyles: [...index.effectStyles]
      .sort((a, b) => a.name.localeCompare(b.name))
      .map(style => ({ name: style.name, id: style.id })),
    gridStyles: [...index.gridStyles]
      .sort((a, b) => a.name.localeCompare(b.name))
      .map(style => ({ name: style.name, id: style.id })),
    scanDurationMs
  };
}

function publicCatalog(record) {
  const payload = {
    catalogVersion: CATALOG_VERSION,
    kitVersion: record.kitVersion,
    fileName: record.fileName,
    generatedAt: record.generatedAt,
    strictResolution: "exact-local-name",
    usage:
      "Save this file. Query a small slice with scripts/query_component_catalog.py; do not paste the full catalog into AI chat.",
    componentSets: record.componentSets.map(
      ({ name, ref, path, ambiguous, textSlots, componentProperties }) => ({
        name,
        ...(ambiguous ? { ref, path, ambiguous: true } : {}),
        ...(textSlots.length ? { textSlots } : {}),
        componentProperties
      })
    ),
    components: record.components.map(
      ({ name, ref, path, ambiguous, textSlots, componentProperties }) => ({
        name,
        ...(ambiguous ? { ref, path, ambiguous: true } : {}),
        ...(textSlots.length ? { textSlots } : {}),
        componentProperties
      })
    ),
    textStyles: record.textStyles.map(({ name, ref, ambiguous }) => ({
      name,
      ...(ambiguous ? { ref, ambiguous: true } : {})
    })),
    paintStyles: record.paintStyles.map(({ name, ref, ambiguous }) => ({
      name,
      ...(ambiguous ? { ref, ambiguous: true } : {})
    })),
    effectStyles: record.effectStyles.map(({ name }) => ({ name })),
    gridStyles: record.gridStyles.map(({ name }) => ({ name }))
  };
  const approxBytes = JSON.stringify(payload).length;
  return {
    ...payload,
    metrics: {
      scanDurationMs: record.scanDurationMs,
      approxBytes,
      approxTokens: Math.ceil(approxBytes / 4),
      ambiguousComponents: [
        ...record.componentSets,
        ...record.components
      ].filter(item => item.ambiguous).length,
      ambiguousTextStyles: record.textStyles.filter(item => item.ambiguous).length,
      ambiguousPaintStyles: record.paintStyles.filter(item => item.ambiguous).length
    }
  };
}

async function saveCatalogRecord(record) {
  await figma.clientStorage.setAsync(cacheKey(), record);
}

async function readCatalogRecord() {
  const record = await figma.clientStorage.getAsync(cacheKey());
  if (
    !record ||
    record.cacheSchemaVersion !== CACHE_SCHEMA_VERSION ||
    record.documentId !== documentId()
  ) {
    return null;
  }
  return record;
}

function cacheSummary(record) {
  if (!record) {
    return {
      status: "NOT_SCANNED",
      generatedAt: null,
      counts: {
        componentSets: 0,
        standaloneComponents: 0,
        textStyles: 0,
        paintStyles: 0
      }
    };
  }
  return {
    status: "READY",
    generatedAt: record.generatedAt,
    scanDurationMs: record.scanDurationMs,
    counts: {
      componentSets: record.componentSets.length,
      standaloneComponents: record.components.length,
      textStyles: record.textStyles.length,
      paintStyles: record.paintStyles.length
    }
  };
}

function collectSpecDependencies(spec) {
  const dependencies = {
    components: new Set(),
    textStyles: new Set(),
    paintStyles: new Set()
  };
  function visit(node) {
    if (node.type === "instance") dependencies.components.add(node.component);
    if (node.type === "text") {
      dependencies.textStyles.add(node.textStyle);
      if (node.fillStyle) dependencies.paintStyles.add(node.fillStyle);
    }
    if (node.type === "container") node.children.forEach(visit);
  }
  for (const group of spec.screenGroups) {
    for (const option of group.options) {
      if (option.backgroundStyle) {
        dependencies.paintStyles.add(option.backgroundStyle);
      }
      option.children.forEach(visit);
    }
  }
  return dependencies;
}

function recordResolver(items) {
  const byRef = new Map(items.map(item => [item.ref, item]));
  const groups = groupedByName(items);
  const byName = uniqueOnlyMap(groups);
  return { byRef, byName, groups };
}

function resolveRecord(resolver, selector, field) {
  const direct = resolver.byRef.get(selector) || resolver.byName.get(selector);
  if (direct) return direct;
  const duplicates = resolver.groups.get(selector);
  if (duplicates && duplicates.length > 1) {
    fail(`${field}: tên "${selector}" bị trùng. Dùng ref chính xác từ catalog.`, {
      availableRefs: duplicates.map(item => ({
        ref: item.ref,
        path: item.path || item.name
      }))
    });
  }
  return null;
}

async function cachedNode(record, expectedType, field) {
  const node = await figma.getNodeByIdAsync(record.id);
  if (!node || node.type !== expectedType || node.name !== record.name) {
    fail(
      `${field}: cache không còn khớp với PO Kit. Bấm "Scan / Refresh PO Kit" rồi thử lại.`
    );
  }
  return node;
}

async function cachedStyle(record, field) {
  const style = await figma.getStyleByIdAsync(record.id);
  if (!style || style.name !== record.name) {
    fail(
      `${field}: cache không còn khớp với PO Kit. Bấm "Scan / Refresh PO Kit" rồi thử lại.`
    );
  }
  return style;
}

async function buildCachedIndexForSpec(spec) {
  const record = await readCatalogRecord();
  if (!record) {
    fail(
      'PO Kit chưa được scan. Bấm "Scan / Refresh PO Kit" một lần trước khi Validate.'
    );
  }
  const required = collectSpecDependencies(spec);
  const componentSetRecords = recordResolver(record.componentSets);
  const componentRecords = recordResolver(record.components);
  const allComponentRecords = recordResolver([
    ...record.componentSets,
    ...record.components
  ]);
  const textStyleRecords = recordResolver(record.textStyles);
  const paintStyleRecords = recordResolver(record.paintStyles);
  const componentSetMap = new Map();
  const standaloneComponentMap = new Map();
  const textStyleMap = new Map();
  const paintStyleMap = new Map();

  for (const name of required.components) {
    const selected = resolveRecord(
      allComponentRecords,
      name,
      `Component "${name}"`
    );
    if (!selected) {
      fail(`Không tìm thấy local component "${name}" trong cached catalog.`);
    }
    if (componentSetRecords.byRef.has(selected.ref)) {
      componentSetMap.set(
        name,
        await cachedNode(selected, "COMPONENT_SET", `Component "${name}"`)
      );
    } else if (componentRecords.byRef.has(selected.ref)) {
      standaloneComponentMap.set(
        name,
        await cachedNode(selected, "COMPONENT", `Component "${name}"`)
      );
    }
  }
  for (const name of required.textStyles) {
    const styleRecord = resolveRecord(
      textStyleRecords,
      name,
      `Text style "${name}"`
    );
    if (!styleRecord) fail(`Không tìm thấy text style "${name}" trong cached catalog.`);
    textStyleMap.set(name, await cachedStyle(styleRecord, `Text style "${name}"`));
  }
  for (const name of required.paintStyles) {
    const styleRecord = resolveRecord(
      paintStyleRecords,
      name,
      `Paint style "${name}"`
    );
    if (!styleRecord) fail(`Không tìm thấy paint style "${name}" trong cached catalog.`);
    paintStyleMap.set(name, await cachedStyle(styleRecord, `Paint style "${name}"`));
  }
  return {
    componentSetMap,
    standaloneComponentMap,
    textStyleMap,
    paintStyleMap,
    cacheGeneratedAt: record.generatedAt
  };
}

function chooseComponent(index, name, field) {
  const componentSet = index.componentSetMap.get(name);
  if (componentSet) {
    if (!componentSet.defaultVariant) {
      fail(`${field}: component set "${name}" không có default variant.`);
    }
    return { component: componentSet.defaultVariant, componentSet };
  }
  const component = index.standaloneComponentMap.get(name);
  if (!component) fail(`${field}: không tìm thấy local component "${name}".`);
  return { component, componentSet: null };
}

function validatePropertyKeys(definitions, properties, field) {
  if (!properties) return;
  const known = definitions || {};
  for (const [key, value] of Object.entries(properties)) {
    if (!Object.prototype.hasOwnProperty.call(known, key)) {
      fail(
        `${field}.${key}: property không tồn tại. Dùng key chính xác từ catalog.`,
        { availableProperties: Object.keys(known).sort() }
      );
    }
    const definition = known[key];
    if (definition.type === "SLOT") {
      fail(`${field}.${key}: Local Bridge chưa hỗ trợ SLOT property.`);
    }
    if (definition.type === "BOOLEAN" && typeof value !== "boolean") {
      fail(`${field}.${key}: BOOLEAN property cần true/false.`);
    }
    if (
      ["TEXT", "VARIANT", "INSTANCE_SWAP"].includes(definition.type) &&
      typeof value !== "string"
    ) {
      fail(`${field}.${key}: ${definition.type} property cần chuỗi.`);
    }
    if (
      definition.type === "VARIANT" &&
      Array.isArray(definition.variantOptions) &&
      !definition.variantOptions.includes(value)
    ) {
      fail(`${field}.${key}: variant "${value}" không tồn tại.`, {
        availableValues: definition.variantOptions
      });
    }
  }
}

function resolveTextOverrides(component, overrides, field) {
  if (!overrides) return [];
  const textNodes = component.findAllWithCriteria({ types: ["TEXT"] });
  const byPath = new Map(
    textNodes.map(node => [relativeNodePath(component, node), node])
  );
  const byNameGroups = groupedByName(textNodes);
  return Object.entries(overrides).map(([selector, characters]) => {
    let node = byPath.get(selector);
    if (!node) {
      const sameName = byNameGroups.get(selector) || [];
      if (sameName.length === 1) node = sameName[0];
      if (sameName.length > 1) {
        fail(`${field}.${selector}: text layer name bị trùng; dùng exact path.`, {
          availablePaths: sameName.map(item =>
            relativeNodePath(component, item)
          )
        });
      }
    }
    if (!node) {
      fail(`${field}.${selector}: không tìm thấy text layer trong component.`, {
        availableTextSlots: [...byPath.keys()].sort()
      });
    }
    return {
      path: relativeNodePath(component, node),
      name: node.name,
      characters
    };
  });
}

function resolveNode(node, field, index, dependencies) {
  if (node.type === "container") {
    return {
      kind: "container",
      source: node,
      children: node.children.map((child, childIndex) =>
        resolveNode(child, `${field}.children[${childIndex}]`, index, dependencies)
      )
    };
  }

  if (node.type === "instance") {
    const resolved = chooseComponent(index, node.component, `${field}.component`);
    const definitions = resolved.componentSet
      ? resolved.componentSet.componentPropertyDefinitions
      : resolved.component.componentPropertyDefinitions;
    validatePropertyKeys(definitions, node.properties, `${field}.properties`);
    const textOverrides = resolveTextOverrides(
      resolved.component,
      node.textOverrides,
      `${field}.textOverrides`
    );
    dependencies.components.add(node.component);
    return { kind: "instance", source: node, textOverrides, ...resolved };
  }

  if (node.type === "text") {
    const textStyle = index.textStyleMap.get(node.textStyle);
    if (!textStyle) {
      fail(`${field}.textStyle: không tìm thấy "${node.textStyle}".`);
    }
    const fillStyle = node.fillStyle
      ? index.paintStyleMap.get(node.fillStyle)
      : null;
    if (node.fillStyle && !fillStyle) {
      fail(`${field}.fillStyle: không tìm thấy "${node.fillStyle}".`);
    }
    dependencies.textStyles.add(textStyle.name);
    if (fillStyle) dependencies.paintStyles.add(fillStyle.name);
    return { kind: "text", source: node, textStyle, fillStyle };
  }

  return { kind: "spacer", source: node };
}

async function resolveSpec(spec) {
  const startedAt = Date.now();
  const nodeCount = validateSpecShape(spec);
  const index = await buildCachedIndexForSpec(spec);
  const actualKitVersion =
    figma.root.getSharedPluginData(KIT_NAMESPACE, KIT_VERSION_KEY) || "UNSTAMPED";
  if (
    actualKitVersion !== "UNSTAMPED" &&
    spec.kitVersion !== actualKitVersion
  ) {
    fail(
      `Kit version mismatch: spec=${spec.kitVersion}, file=${actualKitVersion}.`
    );
  }
  const warnings = [];
  if (actualKitVersion === "UNSTAMPED") {
    warnings.push(
      "PO Kit chưa được Library Owner stamp version; provenance yếu hơn bình thường."
    );
  }
  const dependencies = {
    components: new Set(),
    textStyles: new Set(),
    paintStyles: new Set()
  };
  const groups = spec.screenGroups.map((group, groupIndex) => ({
    source: group,
    options: group.options.map((option, optionIndex) => {
      const backgroundStyle = option.backgroundStyle
        ? index.paintStyleMap.get(option.backgroundStyle)
        : null;
      if (option.backgroundStyle && !backgroundStyle) {
        fail(
          `screenGroups[${groupIndex}].options[${optionIndex}].backgroundStyle: ` +
            `không tìm thấy "${option.backgroundStyle}".`
        );
      }
      if (backgroundStyle) dependencies.paintStyles.add(backgroundStyle.name);
      return {
        source: option,
        backgroundStyle,
        children: option.children.map((node, nodeIndex) =>
          resolveNode(
            node,
            `screenGroups[${groupIndex}].options[${optionIndex}].children[${nodeIndex}]`,
            index,
            dependencies
          )
        )
      };
    })
  }));
  return {
    spec,
    groups,
    nodeCount,
    actualKitVersion,
    resolveDurationMs: Date.now() - startedAt,
    cacheGeneratedAt: index.cacheGeneratedAt,
    warnings,
    dependencies: {
      components: [...dependencies.components].sort(),
      textStyles: [...dependencies.textStyles].sort(),
      paintStyles: [...dependencies.paintStyles].sort()
    }
  };
}

async function loadTextStyleFont(style) {
  if (style.fontName && style.fontName !== figma.mixed) {
    await figma.loadFontAsync(style.fontName);
  }
}

async function loadTextNodeFonts(node) {
  const fonts =
    node.characters.length > 0
      ? node.getRangeAllFontNames(0, node.characters.length)
      : node.fontName !== figma.mixed
        ? [node.fontName]
        : [];
  const unique = new Map(
    fonts.map(font => [`${font.family}/${font.style}`, font])
  );
  for (const font of unique.values()) {
    await figma.loadFontAsync(font);
  }
}

async function applyInstanceTextOverrides(instance, overrides) {
  if (!overrides.length) return;
  const textNodes = instance.findAllWithCriteria({ types: ["TEXT"] });
  const byPath = new Map(
    textNodes.map(node => [relativeNodePath(instance, node), node])
  );
  const byNameGroups = groupedByName(textNodes);
  for (const override of overrides) {
    let textNode = byPath.get(override.path);
    if (!textNode) {
      const sameName = byNameGroups.get(override.name) || [];
      if (sameName.length === 1) textNode = sameName[0];
      if (sameName.length > 1) {
        fail(
          `Text slot "${override.path}" đổi hierarchy sau variant và tên "${override.name}" bị trùng.`,
          {
            availablePaths: sameName.map(node =>
              relativeNodePath(instance, node)
            )
          }
        );
      }
    }
    if (!textNode) {
      fail(
        `Text slot "${override.path}" không tồn tại sau khi áp dụng variant/properties.`,
        {
          expectedLayerName: override.name,
          availableTextSlots: [...byPath.keys()].sort()
        }
      );
    }
    await loadTextNodeFonts(textNode);
    textNode.characters = override.characters;
  }
}

function applyFrameLayout(frame, source) {
  frame.layoutMode = source.layoutMode || "VERTICAL";
  if (frame.layoutMode !== "NONE") {
    frame.itemSpacing = source.gap || 0;
    const padding = source.padding || [0, 0, 0, 0];
    frame.paddingTop = padding[0];
    frame.paddingRight = padding[1];
    frame.paddingBottom = padding[2];
    frame.paddingLeft = padding[3];
    frame.primaryAxisAlignItems = source.primaryAxisAlign || "MIN";
    frame.counterAxisAlignItems = source.counterAxisAlign || "MIN";
    const primarySizing =
      frame.layoutMode === "VERTICAL"
        ? source.verticalSizing
        : source.horizontalSizing;
    const counterSizing =
      frame.layoutMode === "VERTICAL"
        ? source.horizontalSizing
        : source.verticalSizing;
    frame.primaryAxisSizingMode = primarySizing === "HUG" ? "AUTO" : "FIXED";
    frame.counterAxisSizingMode = counterSizing === "HUG" ? "AUTO" : "FIXED";
  }
  frame.clipsContent = source.clipContent === true;
}

function applyExplicitSize(node, source) {
  if (source.width !== undefined && source.height !== undefined) {
    node.resize(source.width, source.height);
  } else if (source.width !== undefined) {
    node.resize(source.width, node.height);
  } else if (source.height !== undefined) {
    node.resize(node.width, source.height);
  }
}

function applyAutoLayoutSizing(node, source, parent) {
  if (!parent || !("layoutMode" in parent) || parent.layoutMode === "NONE") return;
  try {
    if (source.horizontalSizing) node.layoutSizingHorizontal = source.horizontalSizing;
    if (source.verticalSizing) node.layoutSizingVertical = source.verticalSizing;
    if (source.alignSelf) node.layoutAlign = source.alignSelf;
  } catch (error) {
    fail(`Không áp dụng được sizing cho "${node.name}": ${error.message}`);
  }
}

async function createResolvedNode(resolved, parent) {
  const source = resolved.source;
  let node;

  if (resolved.kind === "container") {
    node = figma.createFrame();
    node.name = source.name || "Layout container";
    node.fills = [];
    applyFrameLayout(node, source);
    applyExplicitSize(node, source);
    parent.appendChild(node);
    applyAutoLayoutSizing(node, source, parent);
    for (const child of resolved.children) {
      await createResolvedNode(child, node);
    }
    return node;
  }

  if (resolved.kind === "instance") {
    node = resolved.component.createInstance();
    node.name = source.name || source.component;
    parent.appendChild(node);
    if (source.properties) node.setProperties(source.properties);
    await applyInstanceTextOverrides(node, resolved.textOverrides);
    applyExplicitSize(node, source);
    applyAutoLayoutSizing(node, source, parent);
    return node;
  }

  if (resolved.kind === "text") {
    node = figma.createText();
    node.name = source.name || source.textStyle;
    await loadTextStyleFont(resolved.textStyle);
    await node.setTextStyleIdAsync(resolved.textStyle.id);
    node.characters = source.characters;
    if (resolved.fillStyle) await node.setFillStyleIdAsync(resolved.fillStyle.id);
    if (source.textAlign) node.textAlignHorizontal = source.textAlign;
    if (source.width !== undefined || source.horizontalSizing === "FILL") {
      node.textAutoResize = "HEIGHT";
    }
    applyExplicitSize(node, source);
    parent.appendChild(node);
    applyAutoLayoutSizing(node, source, parent);
    return node;
  }

  node = figma.createFrame();
  node.name = source.name || "Layout spacer";
  node.fills = [];
  node.resize(source.width || 1, source.height);
  parent.appendChild(node);
  applyAutoLayoutSizing(node, source, parent);
  return node;
}

function sectionResize(section, width, height) {
  if ("resizeWithoutConstraints" in section) {
    section.resizeWithoutConstraints(width, height);
  } else {
    section.resize(width, height);
  }
}

async function createOptionBoard(resolved) {
  await figma.currentPage.loadAsync();
  const createdSections = [];
  const viewport = figma.viewport.center;
  let sectionY = viewport.y;

  try {
    for (const group of resolved.groups) {
      const section = figma.createSection();
      section.name = `${group.source.screenId} — ${group.source.screenName} — OPTIONS`;
      section.x = viewport.x;
      section.y = sectionY;
      figma.currentPage.appendChild(section);
      createdSections.push(section);

      let optionX = 48;
      let maxHeight = 0;
      for (const option of group.options) {
        const frame = figma.createFrame();
        frame.name =
          `${group.source.screenId}${option.source.optionId} — ` +
          option.source.direction;
        frame.resize(option.source.width, option.source.height);
        frame.layoutMode = "VERTICAL";
        frame.primaryAxisSizingMode = "FIXED";
        frame.counterAxisSizingMode = "FIXED";
        frame.itemSpacing = 0;
        frame.paddingTop = 0;
        frame.paddingRight = 0;
        frame.paddingBottom = 0;
        frame.paddingLeft = 0;
        frame.clipsContent = true;
        frame.setPluginData(OPTION_ROLE_KEY, OPTION_ROLE);
        frame.setPluginData("project", resolved.spec.project);
        frame.setPluginData("screen-id", group.source.screenId);
        frame.setPluginData("option-id", option.source.optionId);
        frame.setPluginData("direction", option.source.direction);
        section.appendChild(frame);
        frame.x = optionX;
        frame.y = 64;
        if (option.backgroundStyle) {
          await frame.setFillStyleIdAsync(option.backgroundStyle.id);
        } else {
          frame.fills = [];
        }
        for (const child of option.children) {
          await createResolvedNode(child, frame);
        }
        optionX += option.source.width + 64;
        maxHeight = Math.max(maxHeight, option.source.height);
      }
      sectionResize(section, optionX, maxHeight + 128);
      sectionY += maxHeight + 220;
    }
  } catch (error) {
    for (const section of createdSections) {
      if (!section.removed) section.remove();
    }
    throw error;
  }

  const firstSection = createdSections[0];
  figma.currentPage.selection = firstSection ? [firstSection] : [];
  if (createdSections.length) {
    figma.viewport.scrollAndZoomIntoView(createdSections);
  }
  figma.commitUndo();
  return createdSections.map(section => ({ id: section.id, name: section.name }));
}

function selectedOptionFrame() {
  const selection = figma.currentPage.selection;
  if (selection.length !== 1 || selection[0].type !== "FRAME") {
    fail("Hãy chọn đúng một option FRAME đã được Bridge tạo.");
  }
  const frame = selection[0];
  if (frame.getPluginData(OPTION_ROLE_KEY) !== OPTION_ROLE) {
    fail("Selection không phải option frame do Bridge tạo.");
  }
  return frame;
}

function getOrCreateCanonicalSection() {
  const existing = figma.currentPage.children.find(
    node => node.type === "SECTION" && node.name === "✅ CANONICAL SCREENS"
  );
  if (existing) return existing;
  const section = figma.createSection();
  section.name = "✅ CANONICAL SCREENS";
  section.x = figma.viewport.center.x;
  section.y = figma.viewport.center.y;
  sectionResize(section, 1200, 1200);
  figma.currentPage.appendChild(section);
  return section;
}

function promoteSelected() {
  const source = selectedOptionFrame();
  const section = getOrCreateCanonicalSection();
  const screenId = source.getPluginData("screen-id");
  const duplicate = section.children.find(
    node =>
      node.type === "FRAME" &&
      node.getPluginData(OPTION_ROLE_KEY) === CANONICAL_ROLE &&
      node.getPluginData("screen-id") === screenId
  );
  if (duplicate) {
    fail(
      `Canonical screen ${screenId} đã tồn tại. Xóa/reject bản cũ có chủ đích trước khi promote lại.`
    );
  }
  const clone = source.clone();
  clone.name = `✅ ${screenId} — ${source.name}`;
  clone.setPluginData(OPTION_ROLE_KEY, CANONICAL_ROLE);
  section.appendChild(clone);
  const canonicalFrames = section.children.filter(node => node.type === "FRAME");
  const index = canonicalFrames.indexOf(clone);
  clone.x = 48 + (index % 2) * (clone.width + 64);
  clone.y = 64 + Math.floor(index / 2) * (clone.height + 64);
  const neededWidth = Math.max(1200, clone.x + clone.width + 48);
  const neededHeight = Math.max(1200, clone.y + clone.height + 48);
  sectionResize(section, neededWidth, neededHeight);
  figma.currentPage.selection = [clone];
  figma.viewport.scrollAndZoomIntoView([clone]);
  figma.commitUndo();
  return { id: clone.id, name: clone.name, sectionId: section.id };
}

function canonicalFramesByScreenId() {
  const frames = figma.currentPage
    .findAllWithCriteria({ types: ["FRAME"] })
    .filter(
      node => node.getPluginData(OPTION_ROLE_KEY) === CANONICAL_ROLE
    );
  const map = new Map();
  for (const frame of frames) {
    const screenId = frame.getPluginData("screen-id");
    if (!screenId) continue;
    if (map.has(screenId)) {
      fail(`Có nhiều canonical frames cho ${screenId}; không wire mơ hồ.`);
    }
    map.set(screenId, frame);
  }
  return map;
}

function prototypeTrigger(edge) {
  if (edge.trigger === "AFTER_TIMEOUT") {
    return { type: "AFTER_TIMEOUT", timeout: edge.timeout };
  }
  return { type: "ON_CLICK" };
}

function prototypeTransition(edge) {
  if (!edge.transition || edge.transition === "NONE") return null;
  return {
    type: edge.transition,
    easing: { type: "EASE_OUT" },
    duration: edge.duration === undefined ? 0.2 : edge.duration
  };
}

function prototypeAction(edge, canonicalFrames) {
  if (edge.action === "BACK" || edge.action === "CLOSE") {
    return { type: edge.action };
  }
  if (edge.action === "URL") {
    return { type: "URL", url: edge.url, openInNewTab: true };
  }
  const destination = canonicalFrames.get(edge.toScreenId);
  return {
    type: "NODE",
    destinationId: destination.id,
    navigation: edge.action,
    transition: prototypeTransition(edge),
    resetScrollPosition: true,
    resetVideoPosition: true,
    resetInteractiveComponents: false
  };
}

function findTriggerNode(frame, edge, field) {
  if (edge.triggerNodeName === "$FRAME") return frame;
  const matches = frame.findAll(node => node.name === edge.triggerNodeName);
  if (matches.length !== 1) {
    fail(
      `${field}: triggerNodeName "${edge.triggerNodeName}" cần resolve đúng một node, tìm thấy ${matches.length}.`
    );
  }
  const node = matches[0];
  if (!("setReactionsAsync" in node)) {
    fail(`${field}: node "${edge.triggerNodeName}" không hỗ trợ prototype reaction.`);
  }
  return node;
}

async function wireCanonicalPrototype(spec) {
  validateSpecShape(spec);
  const edges = spec.prototype || [];
  if (!edges.length) fail("Spec chưa có prototype edges.");
  const canonicalFrames = canonicalFramesByScreenId();
  const requiredScreenIds = new Set();
  for (const edge of edges) {
    requiredScreenIds.add(edge.fromScreenId);
    if (edge.toScreenId) requiredScreenIds.add(edge.toScreenId);
  }
  const missing = [...requiredScreenIds].filter(id => !canonicalFrames.has(id));
  if (missing.length) {
    fail("Chưa promote đủ canonical screens để wire prototype.", missing.sort());
  }

  const reactionsByNode = new Map();
  edges.forEach((edge, index) => {
    const frame = canonicalFrames.get(edge.fromScreenId);
    const node = findTriggerNode(frame, edge, `prototype[${index}]`);
    const existing = reactionsByNode.get(node) || [];
    existing.push({
      trigger: prototypeTrigger(edge),
      actions: [prototypeAction(edge, canonicalFrames)]
    });
    reactionsByNode.set(node, existing);
  });

  for (const [node, reactions] of reactionsByNode.entries()) {
    await node.setReactionsAsync(reactions);
  }
  const entry = spec.entryScreenId
    ? canonicalFrames.get(spec.entryScreenId)
    : canonicalFrames.get(spec.screenGroups[0].screenId);
  if (entry) {
    figma.currentPage.selection = [entry];
    figma.viewport.scrollAndZoomIntoView([entry]);
  }
  figma.commitUndo();
  return {
    edgeCount: edges.length,
    triggerNodeCount: reactionsByNode.size,
    entryScreenId: spec.entryScreenId || spec.screenGroups[0].screenId,
    note:
      "Figma Plugin API không set được flow starting point; entry frame đã được select để PO bấm Set as starting point."
  };
}

async function getEnvironment() {
  const record = await readCatalogRecord();
  const cache = cacheSummary(record);
  const kitVersion =
    figma.root.getSharedPluginData(KIT_NAMESPACE, KIT_VERSION_KEY) || "UNSTAMPED";
  return {
    pluginName: PLUGIN_NAME,
    page: { id: figma.currentPage.id, name: figma.currentPage.name },
    selection: figma.currentPage.selection.map(node => ({
      id: node.id,
      name: node.name,
      type: node.type,
      role: "getPluginData" in node ? node.getPluginData(OPTION_ROLE_KEY) : ""
    })),
    kitVersion,
    cacheStatus: cache.status,
    cacheGeneratedAt: cache.generatedAt,
    scanDurationMs: cache.scanDurationMs,
    counts: cache.counts
  };
}

function selectedWireframeCandidates() {
  const allowed = new Set(["FRAME", "COMPONENT", "INSTANCE", "GROUP"]);
  const result = [];
  const seen = new Set();

  function add(node) {
    if (!node || !allowed.has(node.type) || seen.has(node.id)) return;
    seen.add(node.id);
    result.push(node);
  }

  for (const node of figma.currentPage.selection) {
    if (node.type === "SECTION") {
      node.children.forEach(add);
    } else {
      add(node);
    }
  }
  if (!result.length) {
    fail(
      "Chọn ít nhất một screen frame, hoặc một section có các screen frames trực tiếp bên trong."
    );
  }
  if (result.length > MAX_WIREFRAME_SCREENS) {
    fail(
      `Selection có ${result.length} screens; tối đa ${MAX_WIREFRAME_SCREENS} mỗi lần sync.`
    );
  }
  return result;
}

function compactPaints(value) {
  if (!Array.isArray(value)) return undefined;
  const paints = value
    .filter(paint => paint && paint.visible !== false)
    .slice(0, 4)
    .map(paint => {
      const result = { type: paint.type };
      if (paint.type === "SOLID" && paint.color) {
        result.color = [
          Math.round(paint.color.r * 255),
          Math.round(paint.color.g * 255),
          Math.round(paint.color.b * 255)
        ];
        if (paint.opacity !== undefined) result.opacity = paint.opacity;
      }
      return result;
    });
  return paints.length ? paints : undefined;
}

function compactComponentProperties(node) {
  if (!("componentProperties" in node) || !node.componentProperties) {
    return undefined;
  }
  const result = {};
  for (const [key, property] of Object.entries(node.componentProperties)) {
    result[key] = {
      type: property.type,
      value:
        typeof property.value === "string" ||
        typeof property.value === "boolean"
          ? property.value
          : String(property.value)
    };
  }
  return Object.keys(result).length ? result : undefined;
}

function compactReactions(node) {
  if (!("reactions" in node) || !Array.isArray(node.reactions)) return undefined;
  const reactions = node.reactions.slice(0, 8).map(reaction => ({
    trigger: reaction.trigger ? reaction.trigger.type : "UNKNOWN",
    actions: Array.isArray(reaction.actions)
      ? reaction.actions.slice(0, 4).map(action => ({
          type: action.type,
          destinationId:
            action.destinationId === null ? null : action.destinationId,
          navigation: action.navigation
        }))
      : []
  }));
  return reactions.length ? reactions : undefined;
}

function compactWireframeNode(node, depth, counter) {
  counter.count += 1;
  if (counter.count > MAX_WIREFRAME_NODES_PER_SCREEN) {
    counter.truncated = true;
    return null;
  }

  const result = {
    id: node.id,
    name: node.name,
    type: node.type
  };
  if ("visible" in node && node.visible === false) result.visible = false;
  if ("opacity" in node && node.opacity !== 1) result.opacity = node.opacity;
  if ("x" in node) result.x = Math.round(node.x * 100) / 100;
  if ("y" in node) result.y = Math.round(node.y * 100) / 100;
  if ("width" in node) result.width = Math.round(node.width * 100) / 100;
  if ("height" in node) result.height = Math.round(node.height * 100) / 100;

  if ("layoutMode" in node && node.layoutMode !== "NONE") {
    result.layoutMode = node.layoutMode;
    result.itemSpacing = node.itemSpacing;
    result.padding = [
      node.paddingTop,
      node.paddingRight,
      node.paddingBottom,
      node.paddingLeft
    ];
    result.primaryAxisAlignItems = node.primaryAxisAlignItems;
    result.counterAxisAlignItems = node.counterAxisAlignItems;
  }
  if ("layoutSizingHorizontal" in node) {
    result.horizontalSizing = node.layoutSizingHorizontal;
    result.verticalSizing = node.layoutSizingVertical;
  }

  const fills = "fills" in node ? compactPaints(node.fills) : undefined;
  const strokes = "strokes" in node ? compactPaints(node.strokes) : undefined;
  if (fills) result.fills = fills;
  if (strokes) result.strokes = strokes;
  if ("cornerRadius" in node && typeof node.cornerRadius === "number") {
    result.cornerRadius = node.cornerRadius;
  }

  if (node.type === "TEXT") {
    result.characters = node.characters.slice(0, 2000);
    result.fontSize =
      typeof node.fontSize === "number" ? node.fontSize : "MIXED";
    result.fontName =
      node.fontName && node.fontName !== figma.mixed
        ? node.fontName
        : "MIXED";
    result.textAlignHorizontal = node.textAlignHorizontal;
    result.textAutoResize = node.textAutoResize;
  }

  const componentProperties = compactComponentProperties(node);
  if (componentProperties) result.componentProperties = componentProperties;
  const reactions = compactReactions(node);
  if (reactions) result.reactions = reactions;

  if (
    depth < MAX_WIREFRAME_DEPTH &&
    "children" in node &&
    Array.isArray(node.children)
  ) {
    const children = [];
    for (const child of node.children) {
      const compact = compactWireframeNode(child, depth + 1, counter);
      if (compact) children.push(compact);
      if (counter.truncated) break;
    }
    if (children.length) result.children = children;
  } else if ("children" in node && node.children.length) {
    counter.truncated = true;
  }
  return result;
}

function inferredScreenId(node, index, used) {
  const match = String(node.name).match(/\bS\d{2,3}[A-Z]?\b/i);
  const base = match
    ? match[0].toUpperCase()
    : `W${String(index + 1).padStart(2, "0")}`;
  let candidate = base;
  let suffix = 2;
  while (used.has(candidate)) {
    candidate = `${base}-${suffix}`;
    suffix += 1;
  }
  used.add(candidate);
  return candidate;
}

async function exportWireframeSelection() {
  const candidates = selectedWireframeCandidates();
  const usedIds = new Set();
  const screens = [];

  for (let index = 0; index < candidates.length; index += 1) {
    const node = candidates[index];
    const counter = { count: 0, truncated: false };
    const outline = compactWireframeNode(node, 0, counter);
    const previewWidth = Math.max(1, Math.min(780, Math.round(node.width)));
    const previewBytes = await node.exportAsync({
      format: "PNG",
      constraint: { type: "WIDTH", value: previewWidth }
    });
    const textCount = "findAll" in node
      ? node.findAll(child => child.type === "TEXT").length
      : node.type === "TEXT"
        ? 1
        : 0;
    screens.push({
      screenId: inferredScreenId(node, index, usedIds),
      nodeId: node.id,
      name: node.name,
      width: node.width,
      height: node.height,
      nodeCount: counter.count,
      textCount,
      truncated: counter.truncated,
      outline,
      previewBytes
    });
  }

  return {
    version: 1,
    source: {
      fileName: figma.root.name,
      pageId: figma.currentPage.id,
      pageName: figma.currentPage.name,
      syncedAt: new Date().toISOString()
    },
    screens
  };
}

figma.ui.onmessage = async message => {
  try {
    if (!message || typeof message !== "object") fail("Message không hợp lệ.");

    if (message.type === "environment") {
      send("environment-result", await getEnvironment());
      return;
    }

    if (message.type === "scan-catalog") {
      const startedAt = Date.now();
      const index = await buildCatalogIndex();
      const record = catalogRecord(index, Date.now() - startedAt);
      await saveCatalogRecord(record);
      send("catalog-result", publicCatalog(record));
      return;
    }

    if (message.type === "load-cached-catalog") {
      const record = await readCatalogRecord();
      if (!record) {
        fail('Chưa có cache. Bấm "Scan / Refresh PO Kit" trước.');
      }
      send("cached-catalog-result", publicCatalog(record));
      return;
    }

    if (message.type === "export-wireframe-selection") {
      send("wireframe-export-result", await exportWireframeSelection());
      return;
    }

    if (message.type === "validate") {
      const resolved = await resolveSpec(message.spec);
      send("validate-result", {
        ok: true,
        project: resolved.spec.project,
        kitVersion: resolved.actualKitVersion,
        screenCount: resolved.groups.length,
        optionCount: resolved.groups.reduce(
          (sum, group) => sum + group.options.length,
          0
        ),
        nodeCount: resolved.nodeCount,
        resolveDurationMs: resolved.resolveDurationMs,
        cacheGeneratedAt: resolved.cacheGeneratedAt,
        dependencies: resolved.dependencies,
        warnings: resolved.warnings
      });
      return;
    }

    if (message.type === "apply") {
      const resolved = await resolveSpec(message.spec);
      const sections = await createOptionBoard(resolved);
      send("apply-result", {
        ok: true,
        project: resolved.spec.project,
        sections,
        resolveDurationMs: resolved.resolveDurationMs,
        warnings: resolved.warnings
      });
      return;
    }

    if (message.type === "promote") {
      send("promote-result", promoteSelected());
      return;
    }

    if (message.type === "wire-prototype") {
      send(
        "prototype-result",
        await wireCanonicalPrototype(message.spec)
      );
      return;
    }

    if (message.type === "close") {
      figma.closePlugin();
      return;
    }

    fail(`Message type không được hỗ trợ: ${String(message.type)}.`);
  } catch (error) {
    send("error", {
      message: error && error.message ? error.message : String(error),
      details: error && error.details ? error.details : null
    });
  }
};
