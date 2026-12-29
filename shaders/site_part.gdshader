shader_type spatial;
// Pièce à part d'un lieu (site_part.gd) : comme ses pièces pleines, mais elle s'allume, un feu la parcourt ou elle se brise.
render_mode cull_disabled;
#define PART
#include "res://shaders/site_solid.gdshaderinc"
