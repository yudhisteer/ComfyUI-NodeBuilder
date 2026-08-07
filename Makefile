# Execute the "targets" in this file with `make <target>` e.g. `make help`.
#
# You can also run multiple in sequence, e.g. `make clean lint test`
#
# See run.sh for more in-depth comments on what each target does.

clean:
	bash run.sh clean

comfyui:
	bash run.sh run_comfyui

test:
	bash run.sh run_tests