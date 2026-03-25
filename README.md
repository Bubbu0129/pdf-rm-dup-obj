# pdf-rm-dup-obj
Remove duplicate objects from PDF
```
usage: main.py [-h] [-f FIRST] [-l LAST] input_file output_file
```
In `main.py`, `spatial_tolerance` refers to the tolerance that dictates decimal precision of objects' spatial coordinates; `recurrence_error` refers to the error allowed in counting the recurrence. For example, when `recurrence_error==1`, any element occurring at least `<pages>-1` is deemed recurrent.
