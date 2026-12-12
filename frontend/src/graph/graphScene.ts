import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { Line2 } from "three/addons/lines/Line2.js";
import { LineGeometry } from "three/addons/lines/LineGeometry.js";
import { LineMaterial } from "three/addons/lines/LineMaterial.js";
import { createGraphLayout, plotHeight } from "./graphLayout";
import type { SourceNode, SourceRelationship } from "../types/playback";
import { connectionKind, connectionStyle, sourceStyle } from "./sourceStyle";
import { createStarMaterial } from "./starMaterial";
import type { TraceLink } from "../investigation/trace";

interface SceneOptions {
  host: HTMLElement;
  label: HTMLElement;
  getView: () => {
    cursor: number;
    focusedId?: string;
    trace?: { sourceId: string; links: TraceLink[] };
    signal?: { id: string; nodeIds: string[] };
  };
  onPick: (ids: string[]) => void;
  onHover: (id?: string) => void;
  onExplore: () => void;
}

interface Star {
  mesh: THREE.Mesh<THREE.PlaneGeometry, THREE.ShaderMaterial>;
  light: ReturnType<typeof createStarMaterial>["uniforms"];
  anchor: THREE.Vector3;
  node: SourceNode;
  born: number | null;
  phase: number;
  featured: number;
  preview: number;
}

interface Path {
  line: Line2;
  edge: SourceRelationship;
  availableAt: number;
  born: number | null;
  opacity: number;
}

interface CameraPose {
  position: THREE.Vector3;
  target: THREE.Vector3;
  zoom: number;
}

const segments = 40;
const plotCoverage = 0.9; // Matches the timeline rail's 5% inset on each end.
const unfold = (progress: number) => 1 - (1 - THREE.MathUtils.clamp(progress, 0, 1)) ** 3;

export function createGraphScene({ host, label, getView, onPick, onHover, onExplore }: SceneOptions) {
  const renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.6));
  renderer.setClearColor(0x000000, 0);
  host.append(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-8, 8, 4, -4, 0.1, 70);
  camera.position.set(0, 0, 18);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.09;
  controls.minAzimuthAngle = -0.96;
  controls.maxAzimuthAngle = 0.96;
  controls.minPolarAngle = 0.76;
  controls.maxPolarAngle = 2.27;
  controls.minZoom = 0.65;
  controls.maxZoom = 3;
  controls.target.set(0, 0, 0);
  controls.update();
  controls.saveState();
  let transition: { from: CameraPose; to: CameraPose; start: number } | null = null;
  function beginExplore() {
    transition = null;
    clearHover();
    onExplore();
  }
  controls.addEventListener("start", beginExplore);

  // Faint field stars sit behind the source graph and are never picked.
  let seed = 391;
  function random() {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  }
  const fieldPoints = Array.from({ length: 180 }, () =>
    new THREE.Vector3((random() - 0.5) * 39, (random() - 0.5) * 24, -6 - random() * 8),
  );
  const fieldGeometry = new THREE.BufferGeometry().setFromPoints(fieldPoints);
  const fieldMaterial = new THREE.PointsMaterial({
    color: 0x95bbdf, size: 1.05, sizeAttenuation: false, transparent: true, opacity: 0.31,
  });
  const field = new THREE.Points(fieldGeometry, fieldMaterial);
  scene.add(field);

  const guidePoints: THREE.Vector3[] = [];
  for (let tick = 0; tick <= 8; tick += 1) {
    const y = -plotHeight / 2 + tick * plotHeight / 8;
    guidePoints.push(new THREE.Vector3(-3.65, y, -1.1), new THREE.Vector3(3.65, y, -1.1));
  }
  const guideGeometry = new THREE.BufferGeometry().setFromPoints(guidePoints);
  const guideMaterial = new THREE.LineBasicMaterial({ color: 0x8cb3d0, transparent: true, opacity: 0.055 });
  scene.add(new THREE.LineSegments(guideGeometry, guideMaterial));

  const cursorGeometry = new THREE.BufferGeometry().setFromPoints([
    new THREE.Vector3(-3.65, 0, -1), new THREE.Vector3(3.65, 0, -1),
  ]);
  const cursorMaterial = new THREE.LineBasicMaterial({ color: 0x91ddc7, transparent: true, opacity: 0.27 });
  const playhead = new THREE.Line(cursorGeometry, cursorMaterial);
  scene.add(playhead);

  const starGeometry = new THREE.PlaneGeometry(1.88, 1.88);
  const stars = new Map<string, Star>();
  const paths = new Map<string, Path>();
  let layout: ReturnType<typeof createGraphLayout> | undefined;
  let framedHeight = plotHeight / (2 * plotCoverage);
  let serial = 0;

  function removePath(id: string, path: Path) {
    scene.remove(path.line);
    path.line.geometry.dispose();
    path.line.material.dispose();
    paths.delete(id);
  }

  function addPath(edge: SourceRelationship, source: Star, target: Star, availableAt: number) {
    const a = target.anchor;
    const b = source.anchor;
    const distance = Math.abs(b.y - a.y);
    const kind = connectionKind(edge.kind);
    const bow = a.x + b.x > 0 ? -1 : 1;
    const rise = bow * Math.min(1.4, 0.36 + distance * (kind === "revision" ? 0.22 : 0.15));
    const bendA = new THREE.Vector3(a.x + rise, THREE.MathUtils.lerp(a.y, b.y, 0.34), a.z - 0.08);
    const bendB = new THREE.Vector3(b.x + rise, THREE.MathUtils.lerp(a.y, b.y, 0.68), b.z - 0.08);
    const curve = new THREE.CubicBezierCurve3(a, bendA, bendB, b);
    const geometry = new LineGeometry();
    geometry.setPositions(curve.getPoints(segments).flatMap((point) => [point.x, point.y, point.z]));
    const material = new LineMaterial({
      color: connectionStyle[kind].color,
      linewidth: 1.3,
      transparent: true,
      depthWrite: false,
      dashed: kind === "inferred",
      dashSize: 0.105,
      gapSize: 0.125,
    });
    const line = new Line2(geometry, material);
    line.computeLineDistances();
    line.visible = false;
    scene.add(line);
    paths.set(edge.id, { edge, line, availableAt, born: null, opacity: 0 });
  }

  function sync(nodes: SourceNode[], edges: SourceRelationship[], edgeDates: ReadonlyMap<string, number>, start: number, end: number) {
    const dated = nodes.filter((node) => node.at !== null);
    type LayoutState = ReturnType<typeof createGraphLayout> & { rangeStart: number; rangeEnd: number };
    const current = layout as LayoutState | undefined;
    if (dated.length && (!current || start < current.rangeStart || end > current.rangeEnd)) {
      layout = Object.assign(createGraphLayout(start, end), { rangeStart: start, rangeEnd: end });
    }
    const ids = new Set(dated.map((node) => node.id));
    const relocated = new Set<string>();
    for (const [id, star] of stars) {
      if (ids.has(id)) continue;
      scene.remove(star.mesh);
      star.mesh.material.dispose();
      stars.delete(id);
    }
    for (const node of dated) {
      if (!layout || node.at === null) continue;
      const prior = stars.get(node.id);
      if (prior) {
        if (prior.node.at !== node.at || prior.node.sourceType !== node.sourceType) {
          const position = layout.place(node.at, node.sourceType, node.id);
          prior.anchor.set(position.x, position.y, position.z);
          prior.mesh.position.copy(prior.anchor);
          prior.light.tint.value.set(sourceStyle[node.sourceType].color);
          relocated.add(node.id);
        }
        prior.node = node;
        continue;
      }
      const position = layout.place(node.at, node.sourceType, node.id);
      const { material, uniforms } = createStarMaterial(sourceStyle[node.sourceType].color, node.role === "primary_evidence");
      const mesh = new THREE.Mesh(starGeometry, material);
      const anchor = new THREE.Vector3(position.x, position.y, position.z);
      mesh.position.copy(anchor);
      mesh.visible = false;
      mesh.renderOrder = 2;
      stars.set(node.id, { node, mesh, light: uniforms, anchor, born: null, phase: ++serial * 1.97, featured: 0, preview: 0 });
      scene.add(mesh);
    }
    const edgeIds = new Set(edges.map((edge) => edge.id));
    for (const [id, path] of paths) {
      if (!edgeIds.has(id) || !stars.has(path.edge.fromId) || !stars.has(path.edge.toId)) removePath(id, path);
    }
    for (const edge of edges) {
      const source = stars.get(edge.fromId);
      const target = stars.get(edge.toId);
      const availableAt = edgeDates.get(edge.id);
      if (!source || !target || availableAt === undefined) continue;
      const prior = paths.get(edge.id);
      if (prior) {
        const same = prior.edge.fromId === edge.fromId && prior.edge.toId === edge.toId && prior.edge.kind === edge.kind;
        if (same && !relocated.has(edge.fromId) && !relocated.has(edge.toId)) {
          prior.availableAt = availableAt;
          continue;
        }
        removePath(edge.id, prior);
      }
      addPath(edge, source, target, availableAt);
    }
  }

  function resize() {
    const width = host.clientWidth;
    const height = host.clientHeight;
    if (!width || !height) return;
    const aspect = width / height;
    const halfHeight = framedHeight;
    const halfWidth = Math.max(3.85, halfHeight * aspect);
    camera.left = -halfWidth;
    camera.right = halfWidth;
    camera.top = halfHeight;
    camera.bottom = -halfHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
  }
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  resize();

  function resetView() {
    transition = null;
    controls.reset();
    let min = -plotHeight / 2;
    let max = plotHeight / 2;
    for (const { anchor } of stars.values()) {
      min = Math.min(min, anchor.y);
      max = Math.max(max, anchor.y);
    }
    const midpoint = (min + max) / 2;
    camera.position.y += midpoint;
    controls.target.y += midpoint;
    framedHeight = (max - min) / (2 * plotCoverage);
    controls.update();
    resize();
  }

  const projected = new THREE.Vector3();
  let press: { x: number; y: number; id: number } | null = null;
  let hovered: string | undefined;
  let pointer: { x: number; y: number } | null = null;
  function setHover(id?: string) {
    if (hovered === id) return;
    hovered = id;
    onHover(id);
    renderer.domElement.classList.toggle("has-star-hover", Boolean(id));
  }
  function clearHover() {
    pointer = null;
    setHover();
  }
  function pointerDown(event: PointerEvent) {
    if (event.button === 0) press = { x: event.clientX, y: event.clientY, id: event.pointerId };
  }
  function hitsAt(x: number, y: number) {
    const rect = renderer.domElement.getBoundingClientRect();
    const hits: { id: string; distance: number }[] = [];
    for (const [id, star] of stars) {
      if (star.born === null) continue;
      projected.copy(star.mesh.position).project(camera);
      if (Math.abs(projected.x) > 1 || Math.abs(projected.y) > 1 || Math.abs(projected.z) > 1) continue;
      const distance = Math.hypot(rect.left + (1 + projected.x) * rect.width / 2 - x,
        rect.top + (1 - projected.y) * rect.height / 2 - y);
      if (distance <= 17) hits.push({ id, distance });
    }
    return hits.sort((a, b) => a.distance - b.distance).map(({ id }) => id);
  }
  function pointerMove(event: PointerEvent) {
    if (event.pointerType !== "touch" && !event.buttons) pointer = { x: event.clientX, y: event.clientY };
  }
  function pointerUp(event: PointerEvent) {
    const initialPress = press;
    press = null;
    if (initialPress?.id !== event.pointerId) return;
    if (Math.hypot(event.clientX - initialPress.x, event.clientY - initialPress.y) > 6) return;
    onPick(hitsAt(event.clientX, event.clientY));
  }
  function pointerCancel() { press = null; clearHover(); }
  renderer.domElement.addEventListener("pointerdown", pointerDown);
  renderer.domElement.addEventListener("pointermove", pointerMove);
  renderer.domElement.addEventListener("pointerleave", clearHover);
  renderer.domElement.addEventListener("pointerup", pointerUp);
  renderer.domElement.addEventListener("pointercancel", pointerCancel);

  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  function pose(): CameraPose {
    return { position: camera.position.clone(), target: controls.target.clone(), zoom: camera.zoom };
  }

  function returnToStory() {
    const from = pose();
    resetView();
    if (motion.matches) return;
    const to = pose();
    if (from.position.equals(to.position) && from.target.equals(to.target) && from.zoom === to.zoom) return;
    controls.enableDamping = false;
    camera.position.copy(from.position);
    controls.target.copy(from.target);
    camera.zoom = from.zoom;
    camera.updateProjectionMatrix();
    controls.update();
    transition = { from, to, start: performance.now() };
  }

  let lastFrame: number | undefined;
  let lastSignalId: string | undefined;
  let signalStarted = 0;
  renderer.setAnimationLoop((now) => {
    const delta = Math.min(64, now - (lastFrame ?? now));
    lastFrame = now;
    const blend = motion.matches ? 1 : 1 - Math.exp(-delta / 205);
    const { cursor, focusedId, trace, signal } = getView();
    if (signal?.id !== lastSignalId) {
      lastSignalId = signal?.id;
      signalStarted = now;
    }
    const flare = signal && !motion.matches ? Math.max(0, 1 - (now - signalStarted) / 1250) : 0;
    const tracing = Boolean(trace?.sourceId);
    const traceEdges = new Map(trace?.links.map((link) => [link.edge.id, link]));
    const neighbors = new Set(trace?.links.map((link) => link.node.id));
    controls.enableDamping = !motion.matches && transition === null;
    if (transition) {
      const phase = motion.matches ? 1 : THREE.MathUtils.clamp((now - transition.start) / 520, 0, 1);
      const eased = phase * phase * (3 - 2 * phase);
      camera.position.lerpVectors(transition.from.position, transition.to.position, eased);
      controls.target.lerpVectors(transition.from.target, transition.to.target, eased);
      camera.zoom = THREE.MathUtils.lerp(transition.from.zoom, transition.to.zoom, eased);
      camera.updateProjectionMatrix();
      if (phase === 1) transition = null;
    }
    controls.update();
    playhead.visible = Boolean(layout);
    playhead.position.y = layout?.yAt(cursor) ?? 0;
    field.position.y = motion.matches ? 0 : -(layout?.yAt(cursor) ?? 0) * 0.14;
    const litId = trace?.sourceId ?? focusedId;
    for (const [id, star] of stars) {
      const visible = star.node.at !== null && star.node.at <= cursor;
      star.born = visible ? star.born ?? now : null;
      const linked = neighbors.has(id);
      star.preview += ((linked && !visible ? 1 : 0) - star.preview) * blend;
      star.mesh.visible = visible || star.preview > 0.015;
      if (!star.mesh.visible) continue;
      const arrival = visible && star.born !== null && !motion.matches ? unfold((now - star.born) / 910) : 1;
      star.featured += ((id === litId ? 1 : linked ? 0.52 : 0) - star.featured) * blend;
      const quietPulse = motion.matches ? 0 : 0.075 * Math.sin(now / 1500 + star.phase);
      const flash = visible && signal?.nodeIds.includes(id) ? flare * flare : 0;
      star.light.prominence.value = Math.max(star.node.role === "primary_evidence" ? 0.66 : 0.13, star.featured);
      star.light.energy.value = visible
        ? arrival * (tracing && !linked && id !== litId ? 0.21 : 0.84 + quietPulse + 0.34 * star.featured) + flash * 1.25
        : star.preview * 0.46;
      star.mesh.position.copy(star.anchor);
      star.mesh.position.y -= (1 - arrival) * 0.34;
      star.mesh.position.z -= (1 - arrival) * 0.5;
      star.mesh.quaternion.copy(camera.quaternion);
      star.mesh.scale.setScalar((0.76 + 0.24 * arrival) * (1 + 0.19 * star.featured + 0.4 * flash));
    }
    for (const path of paths.values()) {
      const { edge, line } = path;
      const traceLink = traceEdges.get(edge.id);
      const preview = Boolean(traceLink?.later);
      const visible = preview || path.availableAt <= cursor;
      path.born = visible ? path.born ?? now : null;
      line.visible = visible;
      if (path.born === null) {
        path.opacity = 0;
        continue;
      }
      const arrival = motion.matches ? 1 : unfold((now - path.born - 150) / 1140);
      const highlighted = edge.fromId === litId || edge.toId === litId;
      const weight = preview ? 0.55 : traceLink || highlighted ? 0.92 : tracing ? 0.08
        : connectionKind(edge.kind) === "revision" ? 0.69 : 0.41;
      path.opacity += (weight - path.opacity) * blend;
      line.material.dashed = preview || connectionKind(edge.kind) === "inferred";
      line.geometry.instanceCount = Math.ceil(segments * arrival);
      line.material.opacity = path.opacity * Math.min(1, arrival * 2.8);
      line.material.linewidth = 0.8 + path.opacity * 1.55;
    }
    if (pointer) setHover(hitsAt(pointer.x, pointer.y)[0]);
    const focus = litId ? stars.get(litId)?.mesh : undefined;
    label.hidden = !focus?.visible;
    if (focus?.visible) {
      projected.copy(focus.position).project(camera);
      label.hidden = Math.abs(projected.x) > 0.84 || Math.abs(projected.y) > 0.94;
      if (!label.hidden) {
        label.toggleAttribute("data-above", projected.y < -0.7);
        label.style.left = (1 + projected.x) * 50 + "%";
        label.style.top = (1 - projected.y) * 50 + "%";
      }
    }
    renderer.render(scene, camera);
  });

  return {
    sync,
    resetView,
    returnToStory,
    dispose() {
      renderer.setAnimationLoop(null);
      observer.disconnect();
      controls.removeEventListener("start", beginExplore);
      controls.dispose();
      renderer.domElement.removeEventListener("pointerdown", pointerDown);
      renderer.domElement.removeEventListener("pointermove", pointerMove);
      renderer.domElement.removeEventListener("pointerleave", clearHover);
      renderer.domElement.removeEventListener("pointerup", pointerUp);
      renderer.domElement.removeEventListener("pointercancel", pointerCancel);
      for (const [id, path] of paths) removePath(id, path);
      for (const star of stars.values()) star.mesh.material.dispose();
      starGeometry.dispose();
      fieldGeometry.dispose();
      fieldMaterial.dispose();
      guideGeometry.dispose();
      guideMaterial.dispose();
      cursorGeometry.dispose();
      cursorMaterial.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}
