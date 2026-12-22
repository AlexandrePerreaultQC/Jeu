extends Logger
## Compte les erreurs de script et du moteur, pour qu'un test ne réussisse pas malgré elles.

var count := 0
var _lock := Mutex.new()


func _log_error(_function: String, _file: String, _line: int, _code: String, _rationale: String,
		_editor_notify: bool, error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
	if error_type == ERROR_TYPE_WARNING:
		return
	_lock.lock()
	count += 1
	_lock.unlock()
