shader_type spatial;
render_mode cull_disabled, specular_disabled, depth_draw_always;
// Les rivières naturelles (toutes finissent à la mer, ou dans une qui y va) : la même eau, qui
// devient transparente à l'embouchure ; les douves et canaux gardent river.gdshader. Elle
// passe en entier par les transparences, après la mer (water_view.gd) : une couture avec une
// partie opaque dessinerait un trait (crevices.gdshader). Elle écrit la profondeur, pour que
// ses virages ne se superposent pas.
#define MOUTH
#include "res://shaders/river.gdshaderinc"
