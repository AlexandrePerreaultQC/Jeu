// La terre brûlée par la météorite (meteor_view.gd) : l'herbe et les petites choses du sol n'y sont plus.
uniform vec4 scorched; // x, z, rayon (m) ; rayon nul : rien n'a brûlé (posé par src/view/scorch.gd)
const float SCORCHED_EDGE = 0.20; // part du rayon dont le bord varie d'une touffe à l'autre

// 1 où tout a brûlé, 0 ailleurs.
float burnt(vec2 at) {
	float grain = fract(sin(dot(floor(at * 2.0), vec2(127.1, 311.7))) * 43758.5453);
	return scorched.z > 0.0 && distance(at, scorched.xy) < scorched.z * (1.0 - SCORCHED_EDGE * grain) ? 1.0 : 0.0;
}
