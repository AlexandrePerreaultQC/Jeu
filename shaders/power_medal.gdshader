shader_type canvas_item;
// Le médaillon d'un pouvoir (power_medal.gd) : un petit bouclier sombre où dort sa brume, et
// l'anneau qui se remplit autour. Tout est calculé : net à toutes les tailles.

uniform vec4 tint : source_color = vec4(1.0);
uniform float fill = 1.0;   // part du tour remplie, depuis le haut
uniform float live = 1.0;   // 1 : le pouvoir répond ; 0 : éteint
uniform float pulse = 0.0;  // de 1 à 0 : l'éclat quand il s'éveille
uniform float cuts = 4.0;   // l'anneau est coupé en autant d'arcs
uniform float bleed = 1.3;  // le carré dessiné déborde du bouclier d'autant : place de la lueur
uniform float points = 90.0; // diamètre du bouclier à l'écran, pour des bords nets
uniform vec4 plate : source_color = vec4(0.02, 0.04, 0.07, 0.72);

const float TURN = 6.28318;
const vec2 BAND = vec2(0.845, 0.955); // l'anneau, du bord intérieur au bord extérieur

float grain(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float cloud(vec2 p) {
	vec2 i = floor(p);
	vec2 f = smoothstep(vec2(0.0), vec2(1.0), fract(p));
	return mix(mix(grain(i), grain(i + vec2(1.0, 0.0)), f.x),
			mix(grain(i + vec2(0.0, 1.0)), grain(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	vec2 p = (UV * 2.0 - 1.0) * bleed;
	float r = length(p);
	float px = 2.0 / points;
	float part = fract(atan(p.x, -p.y) / TURN);
	// Le bouclier et sa brume, qui tourne lentement quand le pouvoir répond.
	float disc = smoothstep(1.0 + px, 1.0 - px, r);
	float spin = TIME * 0.35 + r * 2.4;
	vec2 q = mat2(vec2(cos(spin), sin(spin)), vec2(-sin(spin), cos(spin))) * p;
	float mist = cloud(q * 2.2 + 4.0) * 0.65 + cloud(q * 5.1 - TIME * 0.2) * 0.35;
	mist = smoothstep(0.32, 0.85, mist) * smoothstep(0.86, 0.35, r);
	vec3 color = plate.rgb + tint.rgb * mist * mix(0.10, 0.50, live);
	color += tint.rgb * 0.16 * live * smoothstep(0.9, 0.0, r);
	float alpha = disc * plate.a;
	// L'anneau : sa gorge sombre, puis ce qui est rempli, coupé net en arcs.
	float band = smoothstep(BAND.x - px, BAND.x + px, r) * smoothstep(BAND.y + px, BAND.y - px, r);
	float cut = abs(fract(part * cuts + 0.5) - 0.5) / max(cuts, 1.0) * TURN * r;
	float arc = cuts > 0.5 ? smoothstep(0.035, 0.035 + px, cut) : 1.0;
	float full = step(part, fill) + step(0.9995, fill);
	vec3 lit = mix(tint.rgb * 0.55, tint.rgb, live);
	float head = exp(-abs(part - fill) * TURN * r * 9.0) * step(fill, 0.9995) * step(0.002, fill);
	lit += vec3(0.55) * head;
	vec3 groove = tint.rgb * 0.16;
	color = mix(color, mix(groove, lit, min(full, 1.0)), band * arc);
	alpha = max(alpha, band * arc * 0.95);
	// Le liseré sombre, qui détache le bouclier d'un décor clair.
	color = mix(color, vec3(0.0), smoothstep(BAND.y, BAND.y + px * 2.0, r) * disc * 0.8);
	// Autour, sa lueur ; et l'onde de l'éveil.
	float out_r = max(r - 1.0, 0.0);
	float glow = exp(-out_r * 13.0) * 0.42 * live * smoothstep(bleed, 1.02, r) * (1.0 - disc);
	float wave = mix(bleed, 0.35, pulse * pulse);
	float ring = pulse * smoothstep(0.16, 0.0, abs(r - wave)) * smoothstep(bleed, bleed - 0.12, r);
	color = mix(color, tint.rgb, glow + (1.0 - disc) * ring);
	color += (tint.rgb * 0.5 + 0.35) * ring * disc + tint.rgb * pulse * pulse * 0.5 * disc;
	alpha = max(alpha, max(glow, ring * 0.8));
	COLOR = vec4(color, alpha);
}
