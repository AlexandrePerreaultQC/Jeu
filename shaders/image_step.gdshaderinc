// Les coutures d'une image posée par calcul : là, « texture » croit l'image immense et la rend floue (un trait).
// ux, uy : le vrai pas de l'image d'un point de l'écran à l'autre, sans la couture.

bool seam(vec2 uv, vec2 ux, vec2 uy) {
	vec2 jump = abs(dFdx(uv) - ux) + abs(dFdy(uv) - uy);
	vec2 usual = 0.5 * (abs(ux) + abs(uy)) + 1e-4;
	return jump.x > usual.x || jump.y > usual.y;
}

// Le degré de finesse à lire (textureLod) pour ce pas.
float level_of(vec2 ux, vec2 uy, vec2 size) {
	ux *= size;
	uy *= size;
	return 0.5 * log2(max(max(dot(ux, ux), dot(uy, uy)), 1e-8));
}
