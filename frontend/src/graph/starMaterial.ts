import { Color, ShaderMaterial } from "three";

export function createStarMaterial(color: string, prominent: boolean) {
  const uniforms = {
    tint: { value: new Color(color) },
    energy: { value: 0 },
    prominence: { value: prominent ? 1 : 0 },
  };
  const material = new ShaderMaterial({
    uniforms,
    transparent: true,
    depthWrite: false,
    vertexShader: `
      varying vec2 point;
      void main() {
        point = uv * 2.0 - 1.0;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      varying vec2 point;
      uniform vec3 tint;
      uniform float energy;
      uniform float prominence;
      void main() {
        float radius = length(point);
        float core = exp(-radius * radius * 132.0);
        float shoulder = exp(-radius * radius * 35.0);
        float halo = exp(-radius * radius * 8.4);
        vec2 p = abs(point);
        float beam = exp(-p.x * 81.0 - p.y * 5.7)
                   + 0.68 * exp(-p.y * 91.0 - p.x * 8.2);
        float alpha = 0.89 * core + 0.50 * shoulder + 0.31 * halo
                    + (0.21 + 0.32 * prominence) * beam;
        alpha *= 1.0 - smoothstep(0.64, 0.99, radius);
        vec3 color = mix(tint, vec3(1.0, 0.975, 0.92), clamp(core * 0.9 + beam * 0.21, 0.0, 0.94));
        gl_FragColor = vec4(color, min(1.0, alpha * energy));
        #include <colorspace_fragment>
      }
    `,
  });
  return { material, uniforms };
}
