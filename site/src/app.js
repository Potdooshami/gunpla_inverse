import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

// =========================================================================
// 1. i18n Dictionary (KO / EN)
// =========================================================================
const I18N = {
  ko: {
    nav_studio: "3D 도색·포즈 랩",
    nav_runners: "5개 런너",
    nav_video: "조립 영상",
    nav_poses: "포즈 갤러리",
    nav_about: "기술 소개",
    kit_name: "RX-78-2 건담 [리바이브]",
    kit_meta: "1/144 스케일 · 141개 1:1 부품 · 5개 런너 · 14관절 리깅",
    btn_share: "도색 링크 공유",
    btn_snap: "카드 저장",
    hint: "드래그: 회전 · 휠/핀치: 확대 · 우클릭: 이동",
    tab_paint: "🎨 도색 시뮬",
    tab_pose: "🦾 14관절 포즈",
    tab_manual: "🔧 10단계 조립",
    h_presets: "아이코닉 도색 프리셋",
    h_zones: "부위별 커스텀 컬러 & 군제 도료 매칭",
    btn_reset_paint: "기본값",
    h_finish: "표면 마감 (무광 / 메탈릭)",
    lbl_rough: "무광(Matte) ↔ 유광(Gloss)",
    lbl_metal: "메탈릭(Metallic)",
    h_poses: "실시간 14관절 리깅 포즈 전환",
    h_timeline: "10대 공정 3D 조립 설명서",
    btn_prev: "이전",
    btn_replay: "다시보기",
    btn_next: "다음 스텝 (Next)",
    btn_play: "▶ 자동 연속 조립",
    btn_pause: "⏸ 일시정지",
    sec_runners_t: "1:1 반다이 런너 정투영 뷰어 (5개 런너 · 141부품)",
    sec_runners_s: "런너 위 부품에 마우스를 올리면 실시간 3D 회전 뷰와 부품 정보를 바로 확인할 수 있습니다.",
    part_3d_hint: "런너 위 부품에 마우스를 올리면 3D로 미리봅니다 (드래그 회전 가능)",
    lbl_manual_shot: "설명서 샷",
    lbl_real_shot: "런너 사진샷",
    pmode_3d: "🧊 3D 뷰",
    pmode_manual: "📄 설명서",
    pmode_real: "📷 런너사진",
    pmode_all: "◫ 같이보기",
    rview_3d: "3D",
    rview_manual: "설명서",
    rview_real: "이미지",
    sec_video_t: "10대 공정 3D 자동 조립 설명 영상 (1280×720 HD)",
    sec_video_s: "매뉴얼 순서 그대로 동체 → 머리 → 팔 → 상반신 합체 → 다리 → 허리 → 본체 → 무장까지.",
    sec_poses_t: "스튜디오 히어로 포즈 갤러리",
    sec_poses_s: "14개 강체 관절 리깅과 스튜디오 호리존으로 촬영한 6종 액션 컷.",
    sec_about_t: "엔지니어링 파이프라인 (About KITFRAME 3D)",
    sec_about_s: "Blender 헤드리스 자동 역설계 + CV 0° 런너 정투영 검증 루프 + Three.js WebGL 인터랙티브 랩.",
    toast_copied: "커스텀 도색 공유 링크가 복사되었습니다!",
    toast_saved: "스튜디오 커스텀 카드 PNG가 저장되었습니다!",
    toast_reset: "기본 오리지널 컬러로 초기화되었습니다.",
  },
  en: {
    nav_studio: "3D Paint & Pose Lab",
    nav_runners: "5 Runners",
    nav_video: "Assembly Video",
    nav_poses: "Pose Gallery",
    nav_about: "About",
    kit_name: "RX-78-2 Gundam [Revive]",
    kit_meta: "1/144 Scale · 141 1:1 Parts · 5 Runners · 14-Joint Rig",
    btn_share: "Share Paint URL",
    btn_snap: "Save PNG Card",
    hint: "Drag: Orbit · Scroll/Pinch: Zoom · Right-Drag: Pan",
    tab_paint: "🎨 Paint Lab",
    tab_pose: "🦾 14-Joint Pose",
    tab_manual: "🔧 10-Step Build",
    h_presets: "Iconic Color Presets",
    h_zones: "Per-Zone Custom Colors & Mr. Color Match",
    btn_reset_paint: "Reset",
    h_finish: "Surface Finish (Matte / Metallic)",
    lbl_rough: "Matte ↔ Gloss (Roughness)",
    lbl_metal: "Metallic Sheen",
    h_poses: "Live 14-Joint Rig Pose Switcher",
    h_timeline: "10-Step 3D Assembly Manual",
    btn_prev: "Prev",
    btn_replay: "Replay",
    btn_next: "Next Step",
    btn_play: "▶ Play All",
    btn_pause: "⏸ Pause",
    sec_runners_t: "1:1 Runner Orthographic Inspector (5 Runners · 141 Parts)",
    sec_runners_s: "Hover any part on the runner to inspect its live 3D model, runner code, and assembly step.",
    part_3d_hint: "Hover any part on the runner for live 3D view (drag to orbit)",
    lbl_manual_shot: "Manual Shot",
    lbl_real_shot: "Runner Photo",
    pmode_3d: "🧊 3D View",
    pmode_manual: "📄 Manual",
    pmode_real: "📷 Photo",
    pmode_all: "◫ Compare",
    rview_3d: "3D",
    rview_manual: "Manual",
    rview_real: "Photo",
    sec_video_t: "10-Step 3D Video Instruction Manual (1280×720 HD)",
    sec_video_s: "Full manual sequence: Body → Head → Arms → Upper Body → Legs → Waist → Full Body → Weapons.",
    sec_poses_t: "Studio Hero Pose Gallery",
    sec_poses_s: "6 high-resolution studio action shots posed directly with the 14-joint rigid rig.",
    sec_about_t: "Engineering Pipeline (About KITFRAME 3D)",
    sec_about_s: "Headless Blender procedural reverse-engineering + CV orthographic runner verification + Three.js WebGL.",
    toast_copied: "Custom paint share URL copied to clipboard!",
    toast_saved: "Studio custom paint card PNG saved!",
    toast_reset: "Reset to Original RX-78 default colors.",
  },
};

// =========================================================================
// 2. Color Presets & Real Mr. Color Paint Matcher
// =========================================================================
let COLOR_ZONES = [
  { key: "MAT_ps_white", short: "w", ko: "화이트 장갑", en: "White Armor", def: "#F1F2EE" },
  { key: "MAT_ps_blue", short: "b", ko: "블루 흉부", en: "Blue Chest", def: "#214FA1" },
  { key: "MAT_ps_red", short: "r", ko: "레드 파츠", en: "Red Trim", def: "#C9242B" },
  { key: "MAT_ps_yellow", short: "y", ko: "옐로우 덕트", en: "Yellow Vents", def: "#EAB924" },
  { key: "MAT_ps_dark_grey", short: "g", ko: "프레임·무장", en: "Frame & Rifle", def: "#3C3F46" },
  { key: "MAT_clear_yellow", short: "e", ko: "듀얼 아이", en: "Dual Eyes", def: "#F7D928" },
];

let PAINT_PRESETS = [
  { id: "original", ko: "오리지널 (RX-78)", en: "Original RX-78", c: { w: "#F1F2EE", b: "#214FA1", r: "#C9242B", y: "#EAB924", g: "#3C3F46", e: "#F7D928" }, rough: 0.32, metal: 0.05 },
  { id: "g3", ko: "G-3 건담", en: "G-3 Gundam", c: { w: "#B9C0C8", b: "#47556B", r: "#6E7684", y: "#D4CFC2", g: "#3A3E45", e: "#F5D033" }, rough: 0.45, metal: 0.08 },
  { id: "casval", ko: "샤아 전용 (카스발)", en: "Casval Custom", c: { w: "#D85358", b: "#7A161E", r: "#3B171D", y: "#E8B931", g: "#2E3138", e: "#58F287" }, rough: 0.28, metal: 0.12 },
  { id: "titans", ko: "티탄즈 컬러", en: "Titans Test", c: { w: "#1B253A", b: "#111623", r: "#B8262C", y: "#E59E22", g: "#2E3545", e: "#35E88A" }, rough: 0.34, metal: 0.15 },
  { id: "realtype", ko: "리얼 타입", en: "Real Type", c: { w: "#484D4A", b: "#2A352C", r: "#9B2F27", y: "#C89B3C", g: "#232528", e: "#F5C832" }, rough: 0.58, metal: 0.05 },
  { id: "ecopla", ko: "에코프라 블랙", en: "Ecopla Neon", c: { w: "#181A1F", b: "#101216", r: "#1F232B", y: "#00E5FF", g: "#2A2F3A", e: "#00E5FF" }, rough: 0.24, metal: 0.22 },
];

const MR_COLOR_DB = [
  { code: "C-1", name: "White", hex: "#F2F2EE" },
  { code: "C-2", name: "Black", hex: "#17181C" },
  { code: "C-3", name: "Red", hex: "#C8232A" },
  { code: "C-4", name: "Yellow", hex: "#EBB822" },
  { code: "C-5", name: "Blue", hex: "#1E4B9E" },
  { code: "C-8", name: "Silver", hex: "#C7CED6" },
  { code: "C-9", name: "Gold", hex: "#D4A637" },
  { code: "C-14", name: "Navy Blue", hex: "#1D283D" },
  { code: "C-33", name: "Flat Black", hex: "#202226" },
  { code: "C-35", name: "IJN Gray", hex: "#B8BFC7" },
  { code: "C-38", name: "Olive Drab", hex: "#464D43" },
  { code: "C-40", name: "German Gray", hex: "#3B3E44" },
  { code: "C-58", name: "Orange Yellow", hex: "#E59D20" },
  { code: "C-64", name: "Zaku Green", hex: "#6F8A5B" },
  { code: "C-65", name: "Bright Blue", hex: "#2A64C5" },
  { code: "C-67", name: "Purple", hex: "#66489A" },
  { code: "C-72", name: "Medium Blue", hex: "#47586E" },
  { code: "C-79", name: "Shine Red", hex: "#E63946" },
  { code: "C-81", name: "Russet", hex: "#7A1B20" },
  { code: "C-108", name: "Char Red", hex: "#D64E54" },
  { code: "C-114", name: "RLM23 Red", hex: "#A32A24" },
  { code: "C-138", name: "Clear Green", hex: "#37D67A" },
  { code: "C-311", name: "Gray FS36622", hex: "#D2CFC4" },
  { code: "GX-5", name: "Susie Blue", hex: "#00D8EE" },
];

function hexToRgb(hex) {
  const s = hex.replace("#", "");
  return [parseInt(s.slice(0, 2), 16) || 0, parseInt(s.slice(2, 4), 16) || 0, parseInt(s.slice(4, 6), 16) || 0];
}
function rgbToHsv(r, g, b) {
  r /= 255; g /= 255; b /= 255;
  const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min;
  let h = 0;
  if (d !== 0) {
    if (max === r) h = ((g - b) / d + (g < b ? 6 : 0)) / 6;
    else if (max === g) h = ((b - r) / d + 2) / 6;
    else h = ((r - g) / d + 4) / 6;
  }
  return [h * 360, max === 0 ? 0 : d / max, max];
}
function hsvToHex(h, s, v) {
  h = ((h % 360) + 360) % 360;
  const c = v * s, x = c * (1 - Math.abs(((h / 60) % 2) - 1)), m = v - c;
  let r = 0, g = 0, b = 0;
  if (h < 60) [r, g, b] = [c, x, 0];
  else if (h < 120) [r, g, b] = [x, c, 0];
  else if (h < 180) [r, g, b] = [0, c, x];
  else if (h < 240) [r, g, b] = [0, x, c];
  else if (h < 300) [r, g, b] = [x, 0, c];
  else [r, g, b] = [c, 0, x];
  const toHex = n => Math.round((n + m) * 255).toString(16).padStart(2, "0").toUpperCase();
  return `#${toHex(r)}${toHex(g)}${toHex(b)}`;
}
function matchMrColor(hex) {
  const [r, g, b] = hexToRgb(hex);
  let best = MR_COLOR_DB[0], bestD = 1e9;
  for (const p of MR_COLOR_DB) {
    const [pr, pg, pb] = hexToRgb(p.hex);
    const d = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2;
    if (d < bestD) { bestD = d; best = p; }
  }
  return best.code;
}

// =========================================================================
// 3. Live 14-Joint Pose Presets (Unified Bone Axes: X=Pitch, Y=Yaw, Z=Abduct)
// =========================================================================
const LIVE_POSES = [
  {
    id: "katoki", ko: "카토키 스탠딩", en: "Katoki Stand",
    bones: {
      waist: [3, -6, 0], neck: [8, 8, 0],
      shoulder_r: [-6, -12, -16], elbow_r: [-12, 0, 0],
      shoulder_l: [4, -10, 14], elbow_l: [-18, 0, 0],
      hip_r: [-5, -13, -13], knee_r: [6, 0, 0], ankle_r: [-2, 5, 12],
      hip_l: [-4, 13, 13], knee_l: [6, 0, 0], ankle_l: [-2, -5, -12],
      skirt_f_r: [-10, 0, 0], skirt_f_l: [-10, 0, 0],
    },
  },
  {
    id: "last_shooting", ko: "라스트 슈팅", en: "Last Shooting",
    bones: {
      waist: [-4, -10, 4], neck: [-22, -8, 0],
      shoulder_r: [-135, 0, -10], elbow_r: [-4, 0, 0],
      shoulder_l: [16, 12, 26], elbow_l: [-52, 0, 0],
      hip_r: [-6, -14, -17], knee_r: [8, 0, 0], ankle_r: [-2, 4, 16],
      hip_l: [6, 14, 17], knee_l: [10, 0, 0], ankle_l: [-14, -4, -16],
      skirt_f_r: [-14, 0, 0], skirt_f_l: [-10, 0, 0],
    },
  },
  {
    id: "aerial_fire", ko: "공중 라이플 사격", en: "Aerial Rifle Fire",
    bones: {
      waist: [4, -14, -4], neck: [4, -46, 0],
      shoulder_r: [-42, -64, -24], elbow_r: [-6, 0, 0],
      shoulder_l: [14, -18, 32], elbow_l: [-68, 0, 0],
      hip_r: [-26, -14, -24], knee_r: [30, 0, 0], ankle_r: [24, 4, 10],
      hip_l: [12, 18, 26], knee_l: [48, 0, 0], ankle_l: [28, -4, -12],
      skirt_f_r: [-34, 0, 0], skirt_f_l: [-14, 0, 0],
    },
  },
  {
    id: "hero_aim", ko: "전방 정조준", en: "Hero Rifle Aim",
    bones: {
      waist: [4, -18, 0], neck: [4, 22, -4],
      shoulder_r: [-46, 4, -16], elbow_r: [-10, 0, 0],
      shoulder_l: [-24, -16, 18], elbow_l: [-48, 0, 0],
      hip_r: [-20, -12, -14], knee_r: [24, 0, 0], ankle_r: [-4, 6, 13],
      hip_l: [14, 14, 15], knee_l: [16, 0, 0], ankle_l: [-18, -6, -14],
      skirt_f_r: [-26, 0, 0], skirt_f_l: [-10, 0, 0],
    },
  },
  {
    id: "kneel", ko: "무릎앉아 대기", en: "Kneeling Stance",
    bones: {
      waist: [-12, -24, 0], neck: [4, 28, 0],
      shoulder_r: [-42, 12, -16], elbow_r: [-14, 0, 0],
      shoulder_l: [-20, -14, 18], elbow_l: [-42, 0, 0],
      hip_r: [-84, -8, -10], knee_r: [90, 0, 0], ankle_r: [-6, 4, 6],
      hip_l: [6, 8, 10], knee_l: [108, 0, 0], ankle_l: [48, 0, -6],
      skirt_f_r: [-76, 0, 0], skirt_f_l: [-16, 0, 0],
    },
  },
  {
    id: "rest", ko: "기본 차렷 (Rest)", en: "Neutral Rest",
    bones: {},
  },
];

const MAJOR_STEPS = [
  { n: 1, ko: "1. 동체", en: "1. Body", f: 78 },
  { n: 2, ko: "2. 머리", en: "2. Head", f: 145 },
  { n: 3, ko: "3. 오른팔", en: "3. R-Arm", f: 188 },
  { n: 4, ko: "4. 왼팔", en: "4. L-Arm", f: 242 },
  { n: 5, ko: "5. 상반신 합체", en: "5. Upper Body", f: 282 },
  { n: 6, ko: "6. 오른다리", en: "6. R-Leg", f: 326 },
  { n: 7, ko: "7. 왼다리", en: "7. L-Leg", f: 392 },
  { n: 8, ko: "8. 허리", en: "8. Waist", f: 448 },
  { n: 9, ko: "9. 본체 완성", en: "9. Full Body", f: 492 },
  { n: 10, ko: "10. 무장 장착", en: "10. Weapons", f: 540 },
];

// =========================================================================
// 4. App State & Three.js Scene Setup
// =========================================================================
let lang = document.documentElement.lang === "en" ? "en" : "ko";
let kitCatalog = [];
let activeKitId = new URLSearchParams(window.location.search).get("kit") || "hg/h191";
let activeKitBase = `/assets/${activeKitId}`;
let activeKitMeta = null;
const state = {
  colors: Object.fromEntries(COLOR_ZONES.map(z => [z.short, z.def])),
  roughness: 0.32,
  metalness: 0.05,
  poseId: "katoki",
  mode: "paint", // "paint" | "pose" | "manual"
  playing: false,
  frame: 540,
  beatIndex: 0,
  stepTargetFrame: null, // Smoothly animates ONE sub-step then pauses!
};

// Parse URL parameters if opened from a shared paint/pose link!
function loadStateFromUrl() {
  const sp = new URLSearchParams(window.location.search);
  const c = sp.get("c");
  if (c) {
    c.split(",").forEach(pair => {
      const [k, v] = pair.split(".");
      if (k && v && /^[0-9a-fA-F]{6}$/.test(v) && state.colors[k]) {
        state.colors[k] = "#" + v.toUpperCase();
      }
    });
  }
  if (sp.get("r")) state.roughness = Math.min(1, Math.max(0.05, parseFloat(sp.get("r")) || 0.32));
  if (sp.get("m")) state.metalness = Math.min(1, Math.max(0, parseFloat(sp.get("m")) || 0.05));
  if (sp.get("pose") && LIVE_POSES.some(p => p.id === sp.get("pose"))) state.poseId = sp.get("pose");
}
loadStateFromUrl();

const canvas = document.getElementById("webgl-canvas");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, alpha: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
renderer.shadowMap.enabled = true;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(36, 1, 0.5, 5000);
camera.position.set(-100, 95, 240);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.07;
controls.target.set(0, 62, 0);

// Studio 3-Point + Hemisphere Lighting (millimeter scale: 1 unit = 1 mm, Gundam height = 125 units)
scene.add(new THREE.HemisphereLight(0xdce8ff, 0x1d2433, 1.15));
const keyLight = new THREE.DirectionalLight(0xfff7eb, 2.3);
keyLight.position.set(240, 380, 320);
scene.add(keyLight);
const fillLight = new THREE.DirectionalLight(0x9ec5ff, 0.95);
fillLight.position.set(-320, 180, 180);
scene.add(fillLight);
const rimLight = new THREE.DirectionalLight(0xeef6ff, 1.5);
rimLight.position.set(40, 260, -320);
scene.add(rimLight);

// Subtle studio floor disc (millimeter scale)
const floorMesh = new THREE.Mesh(
  new THREE.CircleGeometry(120, 48),
  new THREE.MeshStandardMaterial({ color: 0x141b29, roughness: 0.72, metalness: 0.1 })
);
floorMesh.rotation.x = -Math.PI / 2;
floorMesh.position.y = -0.5;
scene.add(floorMesh);

let rootModel = null;
let mixer = null;
let allActions = [];
let totalDuration = 20.0;
const materialsByName = new Map();
const bonesByShort = new Map();
const restBoneQuats = new Map();
const targetBoneQuats = new Map();
const runnerNodes = [];
const partNodesByName = new Map();
const runnerPreviewNodesByName = new Map();
let manualData = { part_sub_map: {}, beats: [] };
let runnerPartsData = null;
const runnerHotspotBoxes = new Map(); // runner_id -> [{ info, left, top, width, height }]
let activeRunnerId = "A";
let activeRunnerView = "3d"; // "3d" | "manual" | "real"
let activePartMode = "3d"; // "3d" | "manual" | "real" | "all"
let activePartItem = null; // currently hovered/selected hotspot item
const refImgCache = new Map(); // key -> HTMLImageElement

function loadRefImg(rid, kind, onReady) {
  const key = `${kind}_${rid}`;
  const cached = refImgCache.get(key);
  if (cached && cached.complete && cached.naturalWidth > 0) {
    onReady(cached);
    return;
  }
  const img = new Image();
  img.onload = () => onReady(img);
  img.src = `${activeKitBase}/refs/${kind}_${rid}.webp?v=30`;
  refImgCache.set(key, img);
}

function drawCroppedPartOnCanvas(targetCanvas, img, box) {
  if (!targetCanvas || !img || !box) return;
  const rect = targetCanvas.getBoundingClientRect();
  const cw = Math.max(120, Math.round((rect.width || 320) * Math.min(window.devicePixelRatio, 2)));
  const ch = Math.max(90, Math.round((rect.height || 240) * Math.min(window.devicePixelRatio, 2)));
  if (targetCanvas.width !== cw || targetCanvas.height !== ch) {
    targetCanvas.width = cw;
    targetCanvas.height = ch;
  }
  const ctx = targetCanvas.getContext("2d");
  ctx.fillStyle = "#edf0f5";
  ctx.fillRect(0, 0, cw, ch);

  const iw = img.naturalWidth, ih = img.naturalHeight;
  const padX = Math.max(box.width * 0.32, 2.5);
  const padY = Math.max(box.height * 0.32, 2.5);
  const x0 = Math.max(0, (box.left - padX) / 100) * iw;
  const y0 = Math.max(0, (box.top - padY) / 100) * ih;
  const x1 = Math.min(1, (box.left + box.width + padX) / 100) * iw;
  const y1 = Math.min(1, (box.top + box.height + padY) / 100) * ih;
  const sw = Math.max(8, x1 - x0);
  const sh = Math.max(8, y1 - y0);

  const scale = Math.min((cw - 16) / sw, (ch - 16) / sh);
  const dw = sw * scale, dh = sh * scale;
  const dx = (cw - dw) * 0.5, dy = (ch - dh) * 0.5;
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = "high";
  ctx.drawImage(img, x0, y0, sw, sh, dx, dy, dw, dh);
}

function updatePartRefViews() {
  const refCanvas = document.getElementById("part-ref-canvas");
  const cmpStrip = document.getElementById("part-compare-strip");
  const hint = document.getElementById("part-3d-hint");
  if (!refCanvas || !cmpStrip) return;

  refCanvas.classList.toggle("show", activePartMode === "manual" || activePartMode === "real");
  cmpStrip.classList.toggle("show", activePartMode === "all");
  if (hint) hint.style.display = (activePartMode === "3d" || activePartMode === "all") ? "block" : "none";
  if (!activePartItem) return;

  const rid = activePartItem.info.runner_id;
  if (activePartMode === "manual" || activePartMode === "real") {
    loadRefImg(rid, activePartMode, (img) => drawCroppedPartOnCanvas(refCanvas, img, activePartItem));
  } else if (activePartMode === "all") {
    const cm = document.getElementById("cmp-manual-canvas");
    const cr = document.getElementById("cmp-real-canvas");
    loadRefImg(rid, "manual", (img) => drawCroppedPartOnCanvas(cm, img, activePartItem));
    loadRefImg(rid, "real", (img) => drawCroppedPartOnCanvas(cr, img, activePartItem));
  }
}
let activeVisibleSubs = null; // null = show all assembled parts; Set<string> = isolate active sub-assembly!
let camTargetGoal = null;
let camPosGoal = null;
let activeFloatingTags = []; // [{ node, el, offsetY }]
const _tmpBox3 = new THREE.Box3();
const _tmpVec3 = new THREE.Vector3();

function clearIncomingPartLabels() {
  const hud = document.getElementById("incoming-parts-hud");
  const layer = document.getElementById("part-labels-3d");
  if (hud) { hud.innerHTML = ""; hud.classList.remove("show"); }
  if (layer) layer.innerHTML = "";
  activeFloatingTags = [];
}

function renderIncomingPartLabels(partsList) {
  clearIncomingPartLabels();
  if (state.mode !== "manual" || !partsList || partsList.length === 0) return;
  const hud = document.getElementById("incoming-parts-hud");
  const layer = document.getElementById("part-labels-3d");
  if (!hud || !layer) return;

  hud.classList.add("show");
  partsList.forEach((p, idx) => {
    // 1. Bottom-right crisp part name chip
    const chip = document.createElement("div");
    chip.className = "incoming-chip";
    chip.innerHTML = `<span class="sw" style="background:${p.hex}"></span><div class="info"><div class="top"><span>${p.code}</span><span class="rbadge">RUNNER ${p.runner_id}</span></div><div class="nm">${p.name}</div></div>`;
    hud.appendChild(chip);

    // 2. 3D floating tag pinned to the moving 3D mesh in viewport!
    const node = partNodesByName.get(p.node_name);
    if (node) {
      const tag = document.createElement("div");
      tag.className = "part-tag-3d";
      const shortNm = p.name.replace(new RegExp(`^${p.code}\\s*`, "i"), "");
      tag.innerHTML = `<span class="dot" style="background:${p.hex}"></span><span class="code">${p.code}</span><span>${shortNm}</span>`;
      layer.appendChild(tag);
      activeFloatingTags.push({ node, el: tag, stackIdx: idx });
    }
  });
}

function updateFloatingPartTags() {
  if (activeFloatingTags.length === 0) return;
  const wrap = canvas.parentElement;
  if (!wrap) return;
  const w = wrap.clientWidth, h = wrap.clientHeight;
  for (const item of activeFloatingTags) {
    if (!item.node.visible || item.node.scale.x < 0.05) {
      item.el.style.display = "none";
      continue;
    }
    _tmpBox3.setFromObject(item.node);
    if (_tmpBox3.isEmpty()) {
      item.node.getWorldPosition(_tmpVec3);
    } else {
      _tmpBox3.getCenter(_tmpVec3);
    }
    _tmpVec3.project(camera);
    if (_tmpVec3.z > 1) {
      item.el.style.display = "none";
      continue;
    }
    const sx = (_tmpVec3.x * 0.5 + 0.5) * w;
    const sy = (-_tmpVec3.y * 0.5 + 0.5) * h + (item.stackIdx * 24 - (activeFloatingTags.length - 1) * 12);
    item.el.style.display = "inline-flex";
    item.el.style.left = `${Math.max(12, Math.min(w - 190, sx))}px`;
    item.el.style.top = `${Math.max(76, Math.min(h - 46, sy))}px`;
  }
}

// Kit metadata & GLB loader (populated dynamically via loadKit())
function bindRunnerTabClicks() {
  document.querySelectorAll(".rtab").forEach(btn => {
    btn.onclick = () => {
      document.querySelectorAll(".rtab").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      activeRunnerId = btn.dataset.runner;
      updateRunnerMainImage();
      renderRunnerHotspots(activeRunnerId);
    };
  });
}

function renderKitMetaUI(kit) {
  if (!kit) return;
  const gEl = document.getElementById("kit-grade-badge");
  const tEl = document.getElementById("kit-title-h1");
  const mEl = document.getElementById("kit-meta-sub");
  if (gEl) gEl.textContent = `${kit.code} · 1/144`;
  if (tEl) tEl.textContent = lang === "en" ? kit.name_en : kit.name_ko;
  if (mEl) mEl.textContent = lang === "en" ? kit.subtitle_en : kit.subtitle_ko;

  // Dynamic Runner Tabs + section title
  const rHeading = document.querySelector("#runners h2");
  if (rHeading && Array.isArray(kit.runners) && kit.runners.length > 0) {
    const totalP = kit.runners.reduce((acc, r) => acc + (r.count || 0), 0);
    rHeading.textContent = lang === "en"
      ? `1:1 Bandai Runner Orthographic Viewer (${kit.runners.length} Runners · ${totalP} Parts)`
      : `1:1 반다이 런너 정투영 뷰어 (${kit.runners.length}개 런너 · ${totalP}부품)`;
  }
  const rtWrap = document.getElementById("runner-tabs");
  if (rtWrap && Array.isArray(kit.runners) && kit.runners.length > 0) {
    rtWrap.innerHTML = "";
    kit.runners.forEach((r, idx) => {
      const b = document.createElement("button");
      b.className = "rtab" + (idx === 0 ? " active" : "");
      b.dataset.runner = r.id;
      b.textContent = `Runner ${r.id} (${r.count})`;
      rtWrap.appendChild(b);
    });
    activeRunnerId = kit.runners[0].id;
    bindRunnerTabClicks();
    updateRunnerMainImage();
  }

  // Dynamic Pose Gallery
  const pGrid = document.getElementById("pose-gallery-grid");
  if (pGrid && Array.isArray(kit.poses) && kit.poses.length > 0) {
    pGrid.innerHTML = "";
    kit.poses.forEach((p, idx) => {
      const card = document.createElement("div");
      card.className = "pose-card";
      card.innerHTML = `<img src="${p.url}" alt="${p.label}" loading="lazy" /><div class="cap">${idx + 1}. ${p.label}</div>`;
      pGrid.appendChild(card);
    });
  }

  // Toggle Video Section per kit
  const vSec = document.getElementById("video");
  if (vSec) vSec.style.display = kit.has_video ? "" : "none";
}

function buildKitSwitcherUI() {
  const sw = document.getElementById("kit-switcher");
  if (!sw || kitCatalog.length === 0) return;
  sw.innerHTML = "";
  for (const k of kitCatalog) {
    const b = document.createElement("button");
    b.className = "kit-chip" + (k.id === activeKitId ? " active" : "");
    b.dataset.kit = k.id;
    b.innerHTML = `<span class="kcode">${k.code}</span><span>${lang === "en" ? k.short_en : k.short_ko}</span>`;
    b.onclick = () => {
      if (k.id === activeKitId) return;
      loadKit(k.id, false);
    };
    sw.appendChild(b);
  }
}

// Dedicated Lightweight 3D Part Preview Studio (for Runner Hover!)
const pCanvas = document.getElementById("part-preview-canvas");
let pRenderer = null, pScene = null, pCamera = null, pControls = null, pGroup = null, pDragging = false;
if (pCanvas) {
  pRenderer = new THREE.WebGLRenderer({ canvas: pCanvas, antialias: true, alpha: true });
  pRenderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  pRenderer.toneMapping = THREE.ACESFilmicToneMapping;
  pRenderer.toneMappingExposure = 1.15;
  pScene = new THREE.Scene();
  pCamera = new THREE.PerspectiveCamera(36, 1, 0.1, 2000);
  pCamera.position.set(30, 22, 48);
  pControls = new OrbitControls(pCamera, pCanvas);
  pControls.enableDamping = true;
  pControls.dampingFactor = 0.08;
  pControls.addEventListener("start", () => { pDragging = true; });
  pControls.addEventListener("end", () => { pDragging = false; });
  pScene.add(new THREE.HemisphereLight(0xe4eeff, 0x1e2536, 1.25));
  const pk = new THREE.DirectionalLight(0xfff8ed, 2.3); pk.position.set(60, 90, 80); pScene.add(pk);
  const pf = new THREE.DirectionalLight(0xa4c8ff, 1.0); pf.position.set(-80, 40, 50); pScene.add(pf);
  const pr = new THREE.DirectionalLight(0xf0f6ff, 1.4); pr.position.set(10, 60, -90); pScene.add(pr);
  pGroup = new THREE.Group();
  pScene.add(pGroup);
}

function resizePartPreview() {
  if (!pCanvas || !pRenderer || !pCamera) return;
  const wrap = pCanvas.parentElement;
  if (!wrap) return;
  const w = wrap.clientWidth, h = wrap.clientHeight;
  pRenderer.setSize(w, h, false);
  pCamera.aspect = w / Math.max(h, 1);
  pCamera.updateProjectionMatrix();
}

function showPartIn3DPreview(pinfo) {
  if (!pGroup || !pCamera || !pControls || !pinfo) return;
  const hasCadPreview = Boolean(pinfo.preview_node && runnerPreviewNodesByName.has(pinfo.preview_node));
  const srcNode = hasCadPreview ? runnerPreviewNodesByName.get(pinfo.preview_node) : partNodesByName.get(pinfo.node_name);
  // Update info panel immediately
  const sw = document.getElementById("p3d-sw");
  const cd = document.getElementById("p3d-code");
  const rb = document.getElementById("p3d-runner");
  const nm = document.getElementById("p3d-name");
  const mt = document.getElementById("p3d-meta");
  if (sw) sw.style.background = pinfo.hex || "#CCCCCC";
  if (cd) cd.textContent = pinfo.code;
  if (rb) rb.textContent = `RUNNER ${pinfo.runner_id}`;
  if (nm) nm.textContent = pinfo.name;
  if (mt) mt.textContent = `${pinfo.mat_label} · ${pinfo.step_badge}`;
  if (!srcNode) return;

  // Clear previous preview clone & clone fresh 3D mesh centered at origin!
  while (pGroup.children.length > 0) pGroup.remove(pGroup.children[0]);
  const clone = srcNode.clone(true);
  clone.visible = true;
  clone.position.set(0, 0, 0);
  clone.rotation.set(0, 0, 0);
  clone.scale.set(1, 1, 1);
  clone.traverse(o => { o.visible = true; });
  pGroup.rotation.set(0, 0, 0);
  pGroup.add(clone);
  clone.updateMatrixWorld(true);

  const box = new THREE.Box3().setFromObject(clone);
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3());
  clone.position.sub(center);

  const maxDim = Math.max(size.x, size.y, size.z, 4.0);
  pCamera.near = Math.max(0.05, maxDim * 0.01);
  pCamera.far = Math.max(500, maxDim * 30.0);
  pCamera.updateProjectionMatrix();
  pControls.target.set(0, 0, 0);
  if (hasCadPreview) {
    // Crisp front-3/4 angle so the exact Bandai runner silhouette is immediately recognizable!
    pCamera.position.set(maxDim * 0.36, maxDim * 0.28, maxDim * 1.48);
  } else {
    pCamera.position.set(maxDim * 1.15, maxDim * 0.65, maxDim * 1.75);
  }
  pControls.update();
}

function computeRunnerHotspotsAndInit() {
  if (!rootModel || !runnerPartsData || !mixer || allActions.length === 0) return;
  // Temporarily evaluate at Frame 1 (exact runner positions!) to measure pixel-exact 2D hitboxes
  const savedTime = allActions[0].time;
  const savedVis = new Map();
  runnerNodes.forEach(n => { savedVis.set(n, n.visible); n.visible = true; });
  partNodesByName.forEach(n => { savedVis.set(n, n.visible); n.visible = true; });
  seekAllActions(0);
  rootModel.updateMatrixWorld(true);

  for (const [rid, rmeta] of Object.entries(runnerPartsData)) {
    let ox, oy, visW, visH;
    if (rmeta.origin_offset_mm && rmeta.frame_size_mm) {
      const [fw, fh] = rmeta.frame_size_mm;
      [ox, oy] = rmeta.origin_offset_mm;
      visW = fw * 1.04;
      visH = fh * 1.04;
    } else {
      // Measure actual Frame 1 bounds of this runner's parts directly in Three.js!
      const uBox = new THREE.Box3();
      for (const pinfo of rmeta.parts) {
        const node = partNodesByName.get(pinfo.node_name);
        if (node) uBox.expandByObject(node);
      }
      if (uBox.isEmpty()) {
        const rNode = runnerNodes.find(n => n.name === `RUNNER_${rid}`);
        if (rNode) uBox.setFromObject(rNode);
      }
      ox = (uBox.min.x + uBox.max.x) * 0.5;
      oy = -(uBox.min.z + uBox.max.z) * 0.5;
      visW = Math.max(1.0, (uBox.max.x - uBox.min.x) * 1.28);
      visH = Math.max(1.0, (uBox.max.z - uBox.min.z) * 1.28);
    }
    const items = [];
    for (const pinfo of rmeta.parts) {
      if (Array.isArray(pinfo.cad_box) && pinfo.cad_box.length === 4) {
        const [cl, ct, cw, ch] = pinfo.cad_box;
        items.push({ info: pinfo, left: cl, top: ct, width: cw, height: ch });
        continue;
      }
      const node = partNodesByName.get(pinfo.node_name);
      if (!node) continue;
      const b = new THREE.Box3().setFromObject(node);
      if (b.isEmpty()) continue;
      // glTF Y-up -> Blender runner plane: bx = x, by = -z
      const rxMin = b.min.x - ox, rxMax = b.max.x - ox;
      const ryMin = -b.max.z - oy, ryMax = -b.min.z - oy;
      let left = 50 + (rxMin / visW) * 100;
      let width = ((rxMax - rxMin) / visW) * 100;
      let top = 50 - (ryMax / visH) * 100;
      let height = ((ryMax - ryMin) / visH) * 100;
      if (width < 3.4) { left -= (3.4 - width) * 0.5; width = 3.4; }
      if (height < 3.4) { top -= (3.4 - height) * 0.5; height = 3.4; }
      left = Math.max(0, Math.min(100 - width, left));
      top = Math.max(0, Math.min(100 - height, top));
      items.push({ info: pinfo, left, top, width, height });
    }
    runnerHotspotBoxes.set(rid, items);
  }

  // Restore exact previous animation time & visibility cleanly!
  seekAllActions(savedTime);
  savedVis.forEach((v, n) => { n.visible = v; });
  renderRunnerHotspots(activeRunnerId);
}

function renderRunnerHotspots(rid) {
  activeRunnerId = rid;
  const wrap = document.getElementById("runner-hotspots");
  if (!wrap) return;
  wrap.innerHTML = "";
  const items = runnerHotspotBoxes.get(rid) || [];
  items.forEach((it) => {
    const el = document.createElement("div");
    el.className = "r-hotspot";
    el.dataset.code = it.info.code;
    el.style.left = `${it.left.toFixed(2)}%`;
    el.style.top = `${it.top.toFixed(2)}%`;
    el.style.width = `${it.width.toFixed(2)}%`;
    el.style.height = `${it.height.toFixed(2)}%`;
    const activate = () => {
      wrap.querySelectorAll(".r-hotspot.active").forEach(x => x.classList.remove("active"));
      el.classList.add("active");
      activePartItem = it;
      showPartIn3DPreview(it.info);
      updatePartRefViews();
    };
    el.addEventListener("mouseenter", activate);
    el.addEventListener("click", activate);
    wrap.appendChild(el);
  });
  // Show a signature hero part by default for each runner!
  const heroCodes = { A: "A-15", B: "B-7", C: "C-26", "PC-002": "PC-1", "SB-13": "SB-13-1" };
  const defItem = items.find(it => it.info.code === heroCodes[rid]) || items[0];
  if (defItem) {
    activePartItem = defItem;
    showPartIn3DPreview(defItem.info);
    updatePartRefViews();
  }
}

document.querySelectorAll(".pmode-btn").forEach(btn => {
  btn.onclick = () => {
    activePartMode = btn.dataset.pmode;
    document.querySelectorAll(".pmode-btn").forEach(b => b.classList.toggle("active", b === btn));
    updatePartRefViews();
  };
});

function syncPartVisibilityForCurrentFrame() {
  for (const [pname, node] of partNodesByName.entries()) {
    // Keep runner-only optional parts hidden outside runner view
    if (node.parent && node.parent.name && node.parent.name.startsWith("RUNNER_")) continue;
    let shouldShow = true;
    if (activeVisibleSubs) {
      const sub = manualData.part_sub_map[pname] || "body";
      shouldShow = activeVisibleSubs.has(sub);
    }
    // Never show un-arrived or mid-pop-in shrunken parts (strictly hide while scale < 0.95!)
    if (shouldShow && state.mode === "manual" && state.frame > 50) {
      if (node.scale.x < 0.95 || node.scale.y < 0.95 || node.scale.z < 0.95) {
        shouldShow = false;
      }
    }
    node.visible = shouldShow;
  }
}

function applySubAssemblyVisibility(visibleSubsList) {
  activeVisibleSubs = visibleSubsList ? new Set(visibleSubsList) : null;
  syncPartVisibilityForCurrentFrame();
}

function focusCameraOnVisible(instant = false, camCfg = null) {
  if (!rootModel) return;
  rootModel.updateMatrixWorld(true);
  const box = new THREE.Box3();
  rootModel.traverse((obj) => {
    if (!obj.isMesh) return;
    let p = obj;
    while (p) {
      if (p.visible === false || (p.name && p.name.startsWith("RUNNER_"))) return;
      p = p.parent;
    }
    if (obj.scale.x < 0.05) return;
    box.expandByObject(obj);
  });
  if (box.isEmpty()) return;
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3());
  const maxDim = Math.max(size.x, size.y, size.z, 18.0);
  const azim = camCfg && typeof camCfg.azim === "number" ? camCfg.azim : -22;
  const elev = camCfg && typeof camCfg.elev === "number" ? camCfg.elev : 10;
  const distMult = camCfg && typeof camCfg.dist === "number" ? camCfg.dist : 2.15;
  const radA = (azim * Math.PI) / 180;
  const radE = (elev * Math.PI) / 180;
  const dist = maxDim * distMult;
  const goalPos = new THREE.Vector3(
    center.x + dist * Math.cos(radE) * Math.sin(radA),
    center.y + dist * Math.sin(radE),
    center.z + dist * Math.cos(radE) * Math.cos(radA),
  );
  if (instant) {
    controls.target.copy(center);
    camera.position.copy(goalPos);
    camTargetGoal = null;
    camPosGoal = null;
    controls.update();
  } else {
    camTargetGoal = center;
    camPosGoal = goalPos;
  }
}

function updateManualCalloutUI() {
  const beats = manualData.beats;
  if (!beats || beats.length === 0) return;
  const b = beats[Math.max(0, Math.min(beats.length - 1, state.beatIndex))];
  const bEl = document.getElementById("cur-step-badge");
  const cEl = document.getElementById("cur-step-counter");
  const tEl = document.getElementById("cur-step-caption");
  const pBtn = document.getElementById("prev-step-btn");
  const nBtn = document.getElementById("next-step-btn");
  if (bEl) bEl.textContent = b.badge;
  if (cEl) cEl.textContent = `${state.beatIndex + 1} / ${beats.length}`;
  if (tEl) tEl.textContent = b.caption;
  const mWrap = document.getElementById("cur-step-manual-wrap");
  const mImg = document.getElementById("cur-step-manual-img");
  if (mWrap && mImg) {
    if (b.manual_cut) {
      mImg.src = b.manual_cut;
      mWrap.classList.add("show");
    } else {
      mWrap.classList.remove("show");
    }
  }
  if (pBtn) pBtn.disabled = state.beatIndex <= 0;
  if (nBtn) nBtn.disabled = state.beatIndex >= beats.length - 1;
  document.querySelectorAll(".step-btn").forEach(btn => {
    btn.classList.toggle("active", Number(btn.dataset.major) === b.major);
  });
  renderIncomingPartLabels(b.incoming_parts || []);
}

function goToManualBeat(idx, animateThisStep = true) {
  const beats = manualData.beats;
  if (!beats || beats.length === 0) return;
  const prevSubsKey = activeVisibleSubs ? [...activeVisibleSubs].sort().join(",") : "";
  state.beatIndex = Math.max(0, Math.min(beats.length - 1, idx));
  const b = beats[state.beatIndex];
  state.playing = false;
  updatePlayBtn();

  // 1. Isolate ONLY this sub-assembly (e.g. clicking Right Arm hides Body & Head!)
  applySubAssemblyVisibility(b.visible_subs);
  const newSubsKey = b.visible_subs.slice().sort().join(",");

  // 2. Animate cleanly from beat frame_start (full 100% scale at hover offset) -> frame_end (zero shrunken specks!)
  if (animateThisStep) {
    const span = Math.max(1, b.frame_end - b.frame_start);
    state.stepSpeed = Math.max(3.0, span / 1.35); // Smooth ~1.35s assembly motion per step!
    setManualFrame(b.frame_start);
    state.stepTargetFrame = b.frame_end;
    document.getElementById("btn-vp-replay")?.classList.add("replaying");
  } else {
    state.stepTargetFrame = null;
    document.getElementById("btn-vp-replay")?.classList.remove("replaying");
    setManualFrame(b.frame_end);
  }
  updateManualCalloutUI();

  // 3. ALWAYS glide camera to match this exact Bandai manual diagram cut angle!
  const savedF = state.frame;
  seekAllActions(((b.frame_end - 1) / 599) * totalDuration);
  syncPartVisibilityForCurrentFrame();
  focusCameraOnVisible(false, b.camera || null);
  seekAllActions(((savedF - 1) / 599) * totalDuration);
  syncPartVisibilityForCurrentFrame();
}

function applyColorsAndFinish() {
  for (const z of COLOR_ZONES) {
    const mat = materialsByName.get(z.key);
    if (!mat) continue;
    mat.color.set(state.colors[z.short]);
    if (z.key !== "MAT_clear_yellow") {
      mat.roughness = state.roughness;
      mat.metalness = state.metalness;
    }
    mat.needsUpdate = true;
  }
}

function seekAllActions(timeSec) {
  if (!mixer || allActions.length === 0) return;
  for (const act of allActions) {
    act.time = Math.min(timeSec, act.getClip().duration || totalDuration);
  }
  mixer.update(0);
}

function setPose(poseId) {
  state.poseId = poseId;
  const pose = LIVE_POSES.find(p => p.id === poseId) || LIVE_POSES[0];
  // Snap ALL animation clips cleanly to frame 540 (assembled rest pose) before applying bone targets
  if (mixer && allActions.length > 0) {
    state.playing = false;
    seekAllActions((540 / 600) * totalDuration);
    runnerNodes.forEach(n => { n.visible = false; });
  }
  const deg = Math.PI / 180;
  for (const [short, bone] of bonesByShort.entries()) {
    const restQ = restBoneQuats.get(short);
    const [rx, ry, rz] = pose.bones[short] || [0, 0, 0];
    const deltaQ = new THREE.Quaternion().setFromEuler(new THREE.Euler(rx * deg, ry * deg, rz * deg, "XYZ"));
    targetBoneQuats.set(short, restQ.clone().multiply(deltaQ));
  }
  document.querySelectorAll(".pose-btn").forEach(b => b.classList.toggle("active", b.dataset.pose === poseId));
}

function setManualFrame(frame) {
  state.frame = Math.max(1, Math.min(600, frame));
  if (mixer && allActions.length > 0) {
    seekAllActions(((state.frame - 1) / 599) * totalDuration);
    runnerNodes.forEach(n => { n.visible = state.frame <= 58; });
    syncPartVisibilityForCurrentFrame();
  }
  const sl = document.getElementById("timeline-slider");
  const lb = document.getElementById("frame-val");
  if (sl) sl.value = String(Math.round(state.frame));
  if (lb) lb.textContent = `${Math.round(state.frame)} / 600`;
}

// Multi-Kit GLB & Metadata Loader
const loader = new GLTFLoader();
let loadToken = 0;

function loadKit(kitId, isInitial = false) {
  const myToken = ++loadToken;
  const kit = kitCatalog.find(k => k.id === kitId) || kitCatalog[0] || null;
  activeKitId = kit ? kit.id : kitId;
  activeKitBase = kit ? kit.base_url : `/assets/${activeKitId}`;
  activeKitMeta = kit;

  // Update URL ?kit= cleanly without reload
  if (!isInitial) {
    const u = new URL(window.location.href);
    u.searchParams.set("kit", activeKitId);
    u.searchParams.delete("c");
    window.history.replaceState({}, "", u.toString());
  }

  // Highlight active kit chip
  document.querySelectorAll(".kit-chip").forEach(b => b.classList.toggle("active", b.dataset.kit === activeKitId));

  // Switch back to Paint tab cleanly if switching kits
  if (!isInitial && state.mode === "manual") {
    document.querySelector('.tab-btn[data-tab="paint"]')?.click();
  }

  // Apply kit-specific Color Zones & Paint Presets
  if (kit && Array.isArray(kit.color_zones) && kit.color_zones.length > 0) {
    COLOR_ZONES = kit.color_zones;
    PAINT_PRESETS = kit.paint_presets || PAINT_PRESETS;
    const prevColors = { ...state.colors };
    state.colors = Object.fromEntries(COLOR_ZONES.map(z => [z.short, z.def]));
    if (isInitial) {
      for (const z of COLOR_ZONES) {
        if (prevColors[z.short]) state.colors[z.short] = prevColors[z.short];
      }
    } else {
      state.roughness = (PAINT_PRESETS[0] && PAINT_PRESETS[0].rough) || 0.30;
      state.metalness = (PAINT_PRESETS[0] && PAINT_PRESETS[0].metal) || 0.05;
      state.poseId = "katoki";
    }
    openPaletteZone = null;
    buildPaintUI();
  }
  renderKitMetaUI(kit);

  // Show loader & clear previous model
  const loaderEl = document.getElementById("vp-loader");
  const pctEl = document.getElementById("load-pct");
  if (loaderEl) loaderEl.classList.remove("hidden");
  if (pctEl) pctEl.textContent = "0%";

  if (rootModel) {
    scene.remove(rootModel);
    rootModel = null;
  }
  if (mixer) { mixer.stopAllAction(); mixer = null; }
  allActions = [];
  runnerNodes.length = 0;
  partNodesByName.clear();
  runnerPreviewNodesByName.clear();
  materialsByName.clear();
  bonesByShort.clear();
  restBoneQuats.clear();
  targetBoneQuats.clear();
  runnerHotspotBoxes.clear();
  refImgCache.clear();
  runnerPartsData = null;
  manualData = { part_sub_map: {}, beats: [] };
  state.beatIndex = 0;
  state.playing = false;
  state.stepTargetFrame = null;
  activeVisibleSubs = null;
  clearIncomingPartLabels();

  // Fetch kit manual steps + runner parts metadata
  fetch(`${activeKitBase}/manual_steps.json?v=30`)
    .then(r => r.ok ? r.json() : null)
    .then(d => {
      if (myToken !== loadToken || !d || !Array.isArray(d.beats)) return;
      manualData = d;
      const showRefs = d.has_refs !== false;
      const rv = document.querySelector(".runner-view-toggle");
      const pm = document.querySelector(".part-mode-bar");
      if (rv) rv.style.display = showRefs ? "" : "none";
      if (pm) pm.style.display = showRefs ? "" : "none";
      const im = document.getElementById("runner-img-manual");
      const ir = document.getElementById("runner-img-real");
      if (!showRefs) {
        if (im) im.style.display = "none";
        if (ir) ir.style.display = "none";
      } else {
        if (im) im.style.display = "";
        if (ir) ir.style.display = "";
        updateRunnerMainImage();
      }
      updateManualCalloutUI();
    })
    .catch(() => {});

  fetch(`${activeKitBase}/runner_parts.json?v=30`)
    .then(r => r.ok ? r.json() : null)
    .then(d => {
      if (myToken !== loadToken || !d) return;
      runnerPartsData = d;
      if (rootModel && runnerHotspotBoxes.size === 0) computeRunnerHotspotsAndInit();
      // If kit has dedicated 1:1 Bandai CAD runner part preview meshes, load runner_meshes.glb!
      const needsPreviewGlb = Object.values(d).some(
        r => r && Array.isArray(r.parts) && r.parts.some(p => Boolean(p.preview_node))
      );
      if (needsPreviewGlb) {
        loader.load(
          `${activeKitBase}/runner_meshes.glb?v=30`,
          (pgltf) => {
            if (myToken !== loadToken) return;
            pgltf.scene.traverse((obj) => {
              if (obj.name && obj.name.startsWith("RPART_")) {
                runnerPreviewNodesByName.set(obj.name, obj);
              }
            });
            if (activePartItem) showPartIn3DPreview(activePartItem.info);
          },
          undefined,
          (err) => { console.error("Runner Preview GLB Error:", err); }
        );
      }
    })
    .catch(() => {});

  loader.load(
    `${activeKitBase}/full.glb`,
    (gltf) => {
      if (myToken !== loadToken) return;
      rootModel = gltf.scene;
      scene.add(rootModel);

      // Collect materials, runners, part nodes, and 14-joint bones
      rootModel.traverse((obj) => {
        if (obj.name && obj.name.startsWith("RUNNER_")) runnerNodes.push(obj);
        if (obj.name && obj.name.startsWith("PART_")) partNodesByName.set(obj.name, obj);
        if (obj.isMesh && obj.material) {
          const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
          mats.forEach(m => { if (m && m.name) materialsByName.set(m.name, m); });
        }
        if (obj.isBone && obj.name && obj.name.startsWith("JNT_full_")) {
          const short = obj.name.replace("JNT_full_", "");
          bonesByShort.set(short, obj);
        }
      });

      if (gltf.animations && gltf.animations.length > 0) {
        mixer = new THREE.AnimationMixer(rootModel);
        totalDuration = Math.max(...gltf.animations.map(c => c.duration || 0), 20.0);
        allActions = gltf.animations.map(clip => {
          const act = mixer.clipAction(clip);
          act.play();
          act.paused = true;
          return act;
        });
        // Jump ALL object & rig clips cleanly to assembled rest frame 540!
        seekAllActions((540 / 600) * totalDuration);
      }

      // Record true rest bone quaternions at assembled frame 540
      for (const [short, bone] of bonesByShort.entries()) {
        restBoneQuats.set(short, bone.quaternion.clone());
        targetBoneQuats.set(short, bone.quaternion.clone());
      }

      // Hide runners & frame camera ONLY on assembled Gundam!
      runnerNodes.forEach(n => { n.visible = false; });
      rootModel.updateMatrixWorld(true);
      const box = new THREE.Box3();
      rootModel.traverse((obj) => {
        if (!obj.isMesh) return;
        let p = obj;
        while (p) {
          if (p.visible === false || (p.name && p.name.startsWith("RUNNER_"))) return;
          p = p.parent;
        }
        if (obj.scale.x < 0.05) return;
        box.expandByObject(obj);
      });
      if (box.isEmpty()) box.setFromObject(rootModel);
      const center = box.getCenter(new THREE.Vector3());
      const size = box.getSize(new THREE.Vector3());
      const maxDim = Math.max(size.x, size.y, size.z, 10.0);
      floorMesh.position.set(center.x, box.min.y - 0.5, center.z);
      floorMesh.scale.setScalar(Math.max(0.01, maxDim / 120.0));
      camera.near = Math.max(0.01, maxDim * 0.005);
      camera.far = Math.max(2000, maxDim * 40.0);
      camera.updateProjectionMatrix();
      controls.target.copy(center);
      camera.position.set(center.x - maxDim * 0.72, center.y + maxDim * 0.15, center.z + maxDim * 1.95);
      controls.update();

      applyColorsAndFinish();
      setPose(state.poseId);
      if (runnerPartsData) computeRunnerHotspotsAndInit();
      document.getElementById("vp-loader")?.classList.add("hidden");
    },
    (xhr) => {
      if (myToken !== loadToken) return;
      const el = document.getElementById("load-pct");
      if (el && xhr.total) el.textContent = `${Math.round((xhr.loaded / xhr.total) * 100)}%`;
    },
    (err) => {
      if (myToken !== loadToken) return;
      console.error("GLB Load Error:", err);
      const el = document.getElementById("load-pct");
      if (el) el.textContent = "Load Error";
    }
  );
}

// Bootstrap Multi-Kit Catalog then load selected kit
fetch("/assets/kit_catalog.json?v=30")
  .then(r => r.ok ? r.json() : null)
  .then(cat => {
    if (cat && Array.isArray(cat.kits) && cat.kits.length > 0) {
      kitCatalog = cat.kits;
      if (!kitCatalog.some(k => k.id === activeKitId)) activeKitId = cat.default_kit || kitCatalog[0].id;
      buildKitSwitcherUI();
    }
    loadKit(activeKitId, true);
  })
  .catch(() => loadKit(activeKitId, true));

// Resize & Animation Loop
function resize() {
  const wrap = canvas.parentElement;
  if (!wrap) return;
  const w = wrap.clientWidth, h = wrap.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / Math.max(h, 1);
  camera.updateProjectionMatrix();
  resizePartPreview();
}
window.addEventListener("resize", resize);
resize();

const clock = new THREE.Clock();
function animate() {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.05);
  if (state.mode === "manual") {
    if (state.stepTargetFrame !== null && mixer && allActions.length > 0) {
      // Smoothly animate ONE Bandai manual sub-step (~1.15s), then pause cleanly at frame_end!
      const stepSpeed = state.stepSpeed || 6.5;
      const nextF = state.frame + dt * stepSpeed;
      if (nextF >= state.stepTargetFrame) {
        setManualFrame(state.stepTargetFrame);
        state.stepTargetFrame = null;
        document.getElementById("btn-vp-replay")?.classList.remove("replaying");
      } else {
        setManualFrame(nextF);
      }
    } else if (state.playing && mixer && allActions.length > 0) {
      let nextF = state.frame + dt * 24.0;
      if (nextF > 545) {
        state.playing = false;
        updatePlayBtn();
        nextF = 540;
      }
      setManualFrame(nextF);
      // Sync active beat, sub-assembly isolation, & exact manual-cut camera angle during auto-play
      const bIdx = manualData.beats.findIndex(b => nextF >= b.frame_start && nextF <= b.frame_end);
      if (bIdx >= 0 && bIdx !== state.beatIndex) {
        state.beatIndex = bIdx;
        const b = manualData.beats[bIdx];
        applySubAssemblyVisibility(b.visible_subs);
        updateManualCalloutUI();
        focusCameraOnVisible(false, b.camera || null);
      }
    }
  } else {
    // Smoothly slerp 14 rig bones toward active pose!
    for (const [short, bone] of bonesByShort.entries()) {
      const tq = targetBoneQuats.get(short);
      if (tq) bone.quaternion.slerp(tq, Math.min(1, dt * 8.5));
    }
  }
  // Smooth spherical orbit glide to match each manual diagram cut (never clips through mesh!)
  if (camTargetGoal && camPosGoal) {
    const alpha = Math.min(1, dt * 8.5);
    controls.target.lerp(camTargetGoal, alpha);
    const curSph = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target));
    const goalSph = new THREE.Spherical().setFromVector3(camPosGoal.clone().sub(camTargetGoal));
    let dTheta = goalSph.theta - curSph.theta;
    while (dTheta > Math.PI) dTheta -= Math.PI * 2;
    while (dTheta < -Math.PI) dTheta += Math.PI * 2;
    curSph.theta += dTheta * alpha;
    curSph.phi += (goalSph.phi - curSph.phi) * alpha;
    curSph.radius += (goalSph.radius - curSph.radius) * alpha;
    camera.position.copy(controls.target).add(new THREE.Vector3().setFromSpherical(curSph));
    if (controls.target.distanceTo(camTargetGoal) < 0.3 && camera.position.distanceTo(camPosGoal) < 0.6) {
      controls.target.copy(camTargetGoal);
      camera.position.copy(camPosGoal);
      camTargetGoal = null;
      camPosGoal = null;
    }
  }
  controls.update();
  renderer.render(scene, camera);
  updateFloatingPartTags();
  if (pRenderer && pScene && pCamera && pGroup) {
    if (!pDragging) pGroup.rotation.y += dt * 0.75;
    pControls.update();
    pRenderer.render(pScene, pCamera);
  }
}
controls.addEventListener("start", () => { camTargetGoal = null; camPosGoal = null; });
animate();

// =========================================================================
// 5. UI Wiring (Paint Presets, Color Pickers, Share URL, PNG Card, Poses, Runners)
// =========================================================================
function showToast(msg) {
  const t = document.getElementById("toast");
  if (!t) return;
  t.textContent = msg;
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 2600);
}

let openPaletteZone = null;
const zoneHsvCache = {};

function updateZoneVisuals(short) {
  const hex = state.colors[short];
  const sw = document.getElementById(`pick-${short}`);
  const mc = document.getElementById(`mc-${short}`);
  const hexInp = document.getElementById(`hex-${short}`);
  const pad = document.getElementById(`sv-pad-${short}`);
  const cur = document.getElementById(`sv-cur-${short}`);
  const thumb = document.getElementById(`hue-thumb-${short}`);
  if (sw) sw.style.background = hex;
  if (mc) mc.textContent = matchMrColor(hex);
  if (hexInp && document.activeElement !== hexInp) hexInp.value = hex;
  const hsv = zoneHsvCache[short] || rgbToHsv(...hexToRgb(hex));
  zoneHsvCache[short] = hsv;
  if (pad) pad.style.backgroundColor = hsvToHex(hsv[0], 1, 1);
  if (cur) { cur.style.left = `${hsv[1] * 100}%`; cur.style.top = `${(1 - hsv[2]) * 100}%`; }
  if (thumb) thumb.style.left = `${(hsv[0] / 360) * 100}%`;
}

function setZoneHex(short, hex, keepHsv = false) {
  const clean = hex.toUpperCase();
  state.colors[short] = clean;
  if (!keepHsv) zoneHsvCache[short] = rgbToHsv(...hexToRgb(clean));
  updateZoneVisuals(short);
  applyColorsAndFinish();
  document.querySelectorAll("#preset-grid .preset-btn").forEach(b => b.classList.remove("active"));
}

function resetPaintToDefault() {
  const def = PAINT_PRESETS[0];
  Object.assign(state.colors, def.c);
  state.roughness = def.rough;
  state.metalness = def.metal;
  for (const z of COLOR_ZONES) zoneHsvCache[z.short] = rgbToHsv(...hexToRgb(state.colors[z.short]));
  syncColorInputs();
  applyColorsAndFinish();
  const pGrid = document.getElementById("preset-grid");
  if (pGrid) {
    pGrid.querySelectorAll(".preset-btn").forEach((b, i) => b.classList.toggle("active", i === 0));
  }
  showToast(I18N[lang].toast_reset);
}

function buildPaintUI() {
  const pGrid = document.getElementById("preset-grid");
  pGrid.innerHTML = "";
  for (const pr of PAINT_PRESETS) {
    const btn = document.createElement("button");
    btn.className = "preset-btn";
    btn.innerHTML = `<span class="swatch-dots"><i style="background:${pr.c.w}"></i><i style="background:${pr.c.b}"></i><i style="background:${pr.c.r}"></i></span><span>${lang === "en" ? pr.en : pr.ko}</span>`;
    btn.onclick = () => {
      Object.assign(state.colors, pr.c);
      state.roughness = pr.rough;
      state.metalness = pr.metal;
      for (const z of COLOR_ZONES) zoneHsvCache[z.short] = rgbToHsv(...hexToRgb(state.colors[z.short]));
      syncColorInputs();
      applyColorsAndFinish();
      pGrid.querySelectorAll(".preset-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
    };
    pGrid.appendChild(btn);
  }

  const zWrap = document.getElementById("color-zones");
  zWrap.innerHTML = "";
  const swatchHtml = MR_COLOR_DB.map(p =>
    `<button type="button" class="pal-sw" data-hex="${p.hex}" title="${p.code} ${p.name}" style="background:${p.hex}"></button>`
  ).join("");

  for (const z of COLOR_ZONES) {
    zoneHsvCache[z.short] = rgbToHsv(...hexToRgb(state.colors[z.short]));
    const item = document.createElement("div");
    item.className = "color-zone-item" + (openPaletteZone === z.short ? " open" : "");
    item.dataset.zone = z.short;
    item.innerHTML = `
      <div class="color-row">
        <span>${lang === "en" ? z.en : z.ko}</span>
        <div class="color-right">
          <span class="paint-code" id="mc-${z.short}">${matchMrColor(state.colors[z.short])}</span>
          <button type="button" class="color-swatch-btn" id="pick-${z.short}" style="background:${state.colors[z.short]}" aria-label="Pick color"></button>
        </div>
      </div>
      <div class="palette-drawer">
        <div class="sv-pad" id="sv-pad-${z.short}"><div class="sv-cursor" id="sv-cur-${z.short}"></div></div>
        <div class="hue-bar" id="hue-bar-${z.short}"><div class="hue-thumb" id="hue-thumb-${z.short}"></div></div>
        <div class="palette-swatches">${swatchHtml}</div>
        <div class="palette-foot">
          <input type="text" class="pal-hex" id="hex-${z.short}" value="${state.colors[z.short]}" maxlength="7" spellcheck="false" />
          <button type="button" class="pal-zone-reset" data-reset="${z.short}">↺ ${lang === "en" ? "Default" : "기본"}</button>
        </div>
      </div>
    `;
    zWrap.appendChild(item);

    // Toggle inline palette drawer on row/swatch click
    item.querySelector(".color-row").onclick = () => {
      const willOpen = openPaletteZone !== z.short;
      openPaletteZone = willOpen ? z.short : null;
      zWrap.querySelectorAll(".color-zone-item").forEach(el => {
        el.classList.toggle("open", el.dataset.zone === openPaletteZone);
      });
      if (willOpen) updateZoneVisuals(z.short);
    };

    // 2D Saturation / Brightness Pad pointer drag
    const pad = item.querySelector(`#sv-pad-${z.short}`);
    const handleSv = (e) => {
      const rect = pad.getBoundingClientRect();
      const s = Math.max(0, Math.min(1, (e.clientX - rect.left) / Math.max(1, rect.width)));
      const v = Math.max(0, Math.min(1, 1 - (e.clientY - rect.top) / Math.max(1, rect.height)));
      const h = (zoneHsvCache[z.short] || [0, 0, 1])[0];
      zoneHsvCache[z.short] = [h, s, v];
      setZoneHex(z.short, hsvToHex(h, s, v), true);
    };
    pad.addEventListener("pointerdown", (e) => {
      pad.setPointerCapture(e.pointerId);
      handleSv(e);
    });
    pad.addEventListener("pointermove", (e) => {
      if (e.buttons & 1) handleSv(e);
    });

    // Hue bar pointer drag
    const hueBar = item.querySelector(`#hue-bar-${z.short}`);
    const handleHue = (e) => {
      const rect = hueBar.getBoundingClientRect();
      const h = Math.max(0, Math.min(359.9, ((e.clientX - rect.left) / Math.max(1, rect.width)) * 360));
      const cur = zoneHsvCache[z.short] || [0, 1, 1];
      zoneHsvCache[z.short] = [h, cur[1], cur[2]];
      setZoneHex(z.short, hsvToHex(h, cur[1], cur[2]), true);
    };
    hueBar.addEventListener("pointerdown", (e) => {
      hueBar.setPointerCapture(e.pointerId);
      handleHue(e);
    });
    hueBar.addEventListener("pointermove", (e) => {
      if (e.buttons & 1) handleHue(e);
    });

    // Mr. Color Swatches
    item.querySelectorAll(".pal-sw").forEach(swBtn => {
      swBtn.onclick = () => setZoneHex(z.short, swBtn.dataset.hex);
    });

    // Hex manual input
    const hexInp = item.querySelector(`#hex-${z.short}`);
    hexInp.addEventListener("input", () => {
      const val = hexInp.value.trim();
      if (/^#[0-9a-fA-F]{6}$/.test(val)) setZoneHex(z.short, val);
    });

    // Per-zone default reset
    item.querySelector(".pal-zone-reset").onclick = () => setZoneHex(z.short, z.def);

    updateZoneVisuals(z.short);
  }

  const rSl = document.getElementById("rough-slider");
  const mSl = document.getElementById("metal-slider");
  rSl.value = String(state.roughness);
  mSl.value = String(state.metalness);
  document.getElementById("rough-val").textContent = state.roughness.toFixed(2);
  document.getElementById("metal-val").textContent = state.metalness.toFixed(2);
  rSl.oninput = () => { state.roughness = parseFloat(rSl.value); document.getElementById("rough-val").textContent = state.roughness.toFixed(2); applyColorsAndFinish(); };
  mSl.oninput = () => { state.metalness = parseFloat(mSl.value); document.getElementById("metal-val").textContent = state.metalness.toFixed(2); applyColorsAndFinish(); };

  const resetBtn = document.getElementById("btn-reset-paint");
  if (resetBtn) resetBtn.onclick = resetPaintToDefault;
}

function syncColorInputs() {
  for (const z of COLOR_ZONES) updateZoneVisuals(z.short);
  document.getElementById("rough-slider").value = String(state.roughness);
  document.getElementById("metal-slider").value = String(state.metalness);
  document.getElementById("rough-val").textContent = state.roughness.toFixed(2);
  document.getElementById("metal-val").textContent = state.metalness.toFixed(2);
}

function buildPoseUI() {
  const wrap = document.getElementById("pose-btns");
  wrap.innerHTML = "";
  for (const p of LIVE_POSES) {
    const b = document.createElement("button");
    b.className = "preset-btn pose-btn" + (p.id === state.poseId ? " active" : "");
    b.dataset.pose = p.id;
    b.textContent = lang === "en" ? p.en : p.ko;
    b.onclick = () => setPose(p.id);
    wrap.appendChild(b);
  }
}

function buildStepUI() {
  const wrap = document.getElementById("step-btns");
  wrap.innerHTML = "";
  for (const st of MAJOR_STEPS) {
    const b = document.createElement("button");
    b.className = "step-btn";
    b.dataset.major = String(st.n);
    b.textContent = lang === "en" ? st.en : st.ko;
    b.onclick = () => {
      const idx = manualData.beats.findIndex(bt => bt.major === st.n);
      if (idx >= 0) {
        goToManualBeat(idx, true);
      } else {
        state.playing = false; updatePlayBtn(); setManualFrame(st.f);
      }
    };
    wrap.appendChild(b);
  }
  updateManualCalloutUI();
}

function updatePlayBtn() {
  const btn = document.getElementById("play-btn");
  if (btn) btn.textContent = state.playing ? I18N[lang].btn_pause : I18N[lang].btn_play;
}

// Tabs
document.querySelectorAll(".tab-btn").forEach(btn => {
  btn.onclick = () => {
    const t = btn.dataset.tab;
    state.mode = t;
    document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b === btn));
    document.querySelectorAll(".tab-pane").forEach(p => p.classList.toggle("active", p.id === `pane-${t}`));
    if (t === "manual") {
      document.getElementById("btn-vp-replay")?.classList.add("show");
      goToManualBeat(state.beatIndex, true);
    } else {
      document.getElementById("btn-vp-replay")?.classList.remove("show");
      state.playing = false;
      state.stepTargetFrame = null;
      updatePlayBtn();
      applySubAssemblyVisibility(null); // Restore FULL Gundam cleanly!
      clearIncomingPartLabels();
      setPose(state.poseId);
      focusCameraOnVisible(false);
    }
  };
});

document.getElementById("prev-step-btn").onclick = () => {
  if (state.beatIndex > 0) goToManualBeat(state.beatIndex - 1, false);
};
const replayCurrentStep = () => {
  if (state.mode !== "manual") return;
  goToManualBeat(state.beatIndex, true);
};
document.getElementById("replay-step-btn")?.addEventListener("click", replayCurrentStep);
document.getElementById("btn-vp-replay")?.addEventListener("click", replayCurrentStep);
document.getElementById("next-step-btn").onclick = () => {
  if (state.beatIndex < manualData.beats.length - 1) goToManualBeat(state.beatIndex + 1, true);
};
document.getElementById("play-btn").onclick = () => {
  state.stepTargetFrame = null;
  state.playing = !state.playing;
  if (state.playing && state.frame >= 538) goToManualBeat(0, false);
  updatePlayBtn();
};
document.getElementById("timeline-slider").oninput = (e) => {
  state.playing = false; state.stepTargetFrame = null; updatePlayBtn();
  const f = parseFloat(e.target.value);
  setManualFrame(f);
  const bIdx = manualData.beats.findIndex(b => f >= b.frame_start && f <= b.frame_end);
  if (bIdx >= 0) {
    state.beatIndex = bIdx;
    applySubAssemblyVisibility(manualData.beats[bIdx].visible_subs);
    updateManualCalloutUI();
  } else {
    applySubAssemblyVisibility(null);
  }
};

// Share URL (Zero-Server Viral Paint Link!)
document.getElementById("btn-share").onclick = async () => {
  const cStr = COLOR_ZONES.map(z => `${z.short}.${state.colors[z.short].replace("#", "")}`).join(",");
  const url = `${window.location.origin}${window.location.pathname}?kit=${activeKitId}&c=${cStr}&r=${state.roughness.toFixed(2)}&m=${state.metalness.toFixed(2)}&pose=${state.poseId}`;
  window.history.replaceState({}, "", url);
  try { await navigator.clipboard.writeText(url); } catch (_) {}
  showToast(I18N[lang].toast_copied);
};

// Save Custom Studio Card PNG
document.getElementById("btn-snap").onclick = () => {
  renderer.render(scene, camera);
  const out = document.createElement("canvas");
  const w = canvas.width, h = canvas.height;
  out.width = w; out.height = h + 74;
  const ctx = out.getContext("2d");
  ctx.fillStyle = "#0e131d";
  ctx.fillRect(0, 0, out.width, out.height);
  ctx.drawImage(canvas, 0, 0);
  ctx.fillStyle = "#131a27";
  ctx.fillRect(0, h, w, 74);
  ctx.fillStyle = "#eab924";
  ctx.font = "bold 18px sans-serif";
  ctx.fillText("KITFRAME 3D  |  HGUC #191 RX-78-2 CUSTOM PAINT CARD", 20, h + 30);
  let sx = 20;
  for (const z of COLOR_ZONES) {
    ctx.fillStyle = state.colors[z.short];
    ctx.fillRect(sx, h + 42, 18, 18);
    ctx.strokeStyle = "rgba(255,255,255,0.4)";
    ctx.strokeRect(sx, h + 42, 18, 18);
    ctx.fillStyle = "#cdd6e6";
    ctx.font = "13px monospace";
    ctx.fillText(matchMrColor(state.colors[z.short]), sx + 24, h + 56);
    sx += 88;
  }
  const a = document.createElement("a");
  a.download = `kitframe_h191_${state.poseId}.png`;
  a.href = out.toDataURL("image/png");
  a.click();
  showToast(I18N[lang].toast_saved);
};

function updateRunnerMainImage() {
  const img3d = document.getElementById("runner-img-3d");
  const imgMan = document.getElementById("runner-img-manual");
  const imgReal = document.getElementById("runner-img-real");
  if (!img3d) return;

  const s3d = `${activeKitBase}/runners/runner_${activeRunnerId}.webp?v=30`;
  if (!img3d.src.endsWith(s3d)) img3d.src = s3d;

  if (imgMan && imgReal && manualData.has_refs !== false) {
    const sMan = `${activeKitBase}/refs/manual_${activeRunnerId}.webp?v=30`;
    const sReal = `${activeKitBase}/refs/real_${activeRunnerId}.webp?v=30`;
    if (!imgMan.src.endsWith(sMan)) imgMan.src = sMan;
    if (!imgReal.src.endsWith(sReal)) imgReal.src = sReal;
    imgMan.classList.toggle("show", activeRunnerView === "manual");
    imgReal.classList.toggle("show", activeRunnerView === "real");
  }
}

// Runner Tabs
bindRunnerTabClicks();

// Runner Stage Top-Right View Toggle (3D / 설명서 / 이미지)
document.querySelectorAll(".rv-btn").forEach(btn => {
  btn.onclick = () => {
    activeRunnerView = btn.dataset.rview;
    document.querySelectorAll(".rv-btn").forEach(b => b.classList.toggle("active", b === btn));
    updateRunnerMainImage();
  };
});

// Manual Step Cut Click-to-Zoom Lightbox
const mWrapBtn = document.getElementById("cur-step-manual-wrap");
const mLightbox = document.getElementById("manual-lightbox");
const mLightboxImg = document.getElementById("manual-lightbox-img");
if (mWrapBtn && mLightbox && mLightboxImg) {
  mWrapBtn.onclick = () => {
    const src = document.getElementById("cur-step-manual-img")?.src;
    if (src) { mLightboxImg.src = src; mLightbox.classList.add("show"); }
  };
  mLightbox.onclick = () => mLightbox.classList.remove("show");
}

// Language Toggle
function applyLang() {
  const dict = I18N[lang];
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const k = el.getAttribute("data-i18n");
    if (dict[k]) el.textContent = dict[k];
  });
  document.getElementById("lang-toggle").textContent = lang === "ko" ? "EN" : "한국어";
  buildKitSwitcherUI();
  renderKitMetaUI(activeKitMeta);
  buildPaintUI();
  buildPoseUI();
  buildStepUI();
  updatePlayBtn();
}
document.getElementById("lang-toggle").onclick = () => {
  lang = lang === "ko" ? "en" : "ko";
  applyLang();
};

applyLang();
