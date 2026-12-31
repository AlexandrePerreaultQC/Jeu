extends RefCounted
## Le rapport à lire : une page HTML et un petit fichier JSON pour la publication.

const Comparer := preload("res://tools/controle/comparer.gd")

const NAMES := {"vert": "VERT", "a_regarder": "À REGARDER", "rouge": "ROUGE"}
const COLORS := {"vert": "#1e7b34", "a_regarder": "#b36b00", "rouge": "#b3261e"}
const ADVICE := {
	"vert": "La version peut être publiée.",
	"a_regarder": "Des images ont changé. Regardez-les : si c'est voulu, lancez Approuver.bat.",
	"rouge": "Ne pas publier : quelque chose est brisé.",
}


static func advice(report: Dictionary) -> String:
	if not report.get("court", false):
		return ADVICE[report.verdict]
	var seen: String = {"vert": "Rien à signaler.", "a_regarder": "Des images ont changé : regardez-les.",
			"rouge": "Quelque chose est brisé."}[report.verdict]
	return seen + " Contrôle court : il n'autorise pas à publier."


## report : {verdict, commit, reference, date, approved, sections: [{title, status, rows: [{label, status,
## detail, images: [chemins]}]}]}
static func write(folder: String, report: Dictionary) -> void:
	var html := "<!DOCTYPE html><html lang=\"fr\"><meta charset=\"utf-8\"><title>Contrôle %s</title>" % _safe(report.commit)
	html += "<style>body{font-family:sans-serif;margin:2em;max-width:1100px}b.s{color:#fff;padding:2px 8px;border-radius:4px}" \
			+ "img{width:340px;margin:2px}td{padding:4px 10px;vertical-align:top}</style>"
	html += "<h1>%s</h1><p>%s</p><p>Version %s, comparée à %s, le %s.%s</p>" % [_badge(report.verdict),
			advice(report), _safe(report.commit), _safe(report.reference), _safe(report.date),
			" Changements d'images approuvés." if report.get("approved", false) else ""]
	for section: Dictionary in report.sections:
		html += "<h2>%s %s</h2><table>" % [_badge(section.status), _safe(section.title)]
		# Ce qui ne va pas en premier.
		var rows: Array = section.rows.filter(func(r: Dictionary) -> bool: return r.status != Comparer.OK) \
				+ section.rows.filter(func(r: Dictionary) -> bool: return r.status == Comparer.OK)
		for row: Dictionary in rows:
			html += "<tr><td>%s</td><td>%s<br><small>%s</small>" % [_badge(row.status), _safe(row.label),
					_safe(row.get("detail", ""))]
			if not row.get("images", []).is_empty():
				html += "<br>"
				for path: String in row.images:
					html += "<a href=\"%s\"><img src=\"%s\"></a>" % [path, path]
			html += "</td></tr>"
		html += "</table>"
	_save(folder + "/rapport.html", html)
	_save(folder + "/rapport.json", JSON.stringify(report, "\t"))


static func _badge(status: String) -> String:
	return "<b class=\"s\" style=\"background:%s\">%s</b>" % [COLORS[status], NAMES[status]]


static func _safe(text: String) -> String:
	return text.xml_escape()


static func _save(path: String, text: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	file.store_string(text)
