// L'éveil d'une pièce à part d'un lieu (src/view/site_part.gd) : ce qui luit, ses flammes, ses halos et ses lueurs au
// sol s'allument ensemble. Partout ailleurs, ces valeurs restent celles d'ici : allumé, comme sur le modèle.
instance uniform float wake = 1.0;   // 0, éteint ; 1, comme sur le modèle ; plus, réveillé
instance uniform float dull = -1.0;  // l'éveil là où le feu n'est pas encore rendu ; négatif : rien n'y paraît
instance uniform vec4 front = vec4(0.0, 0.0, 0.0, -1.0); // un feu qui court : d'où il part, et jusqu'où il est rendu (m) ; négatif : il est partout
const float HEAD = 1.6;              // m : la tête du feu, plus vive

// À cet endroit (même repère que front) ; négatif : rien n'y paraît encore.
float woken(vec3 at) {
	if (front.w < 0.0) {
		return wake;
	}
	float behind = front.w - distance(at, front.xyz);
	return behind < 0.0 ? dull : wake * (1.0 + 1.5 * (1.0 - smoothstep(0.0, HEAD, behind)));
}
