class_name Constellation
extends RefCounted
## Secret puzzle on the quilt (addendum 2 م٢-٣ ٣): stand on the printed stars in the same order as the stars
## carved around the moon on the headboard — largest carved star first (decision 10).
## A wrong star resets the sequence (it counts as a fresh start if it is the first star).

signal progressed(n: int)
signal solved
signal reset

var order: Array[int] = [0, 1, 2, 3, 4, 5]
var progress := 0
var done := false

## Press star `i`. Returns the progress after the press (0..order.size()).
func step(i: int) -> int:
	if done: return progress
	if progress < order.size() and i == order[progress]:
		progress += 1
		progressed.emit(progress)
		if progress == order.size():
			done = true
			solved.emit()
	elif progress > 0 and i == order[progress - 1]:
		pass   # still standing on (or re-landing on) the last correct star: no change
	else:
		var was := progress
		progress = 1 if i == order[0] else 0
		if was > 0: reset.emit()
		progressed.emit(progress)
	return progress
