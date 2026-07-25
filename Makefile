PYTHON ?= python3
MOJO ?= mojo
PYTHON_LIB := $(shell $(PYTHON) -c 'import sysconfig; name=sysconfig.get_config_var("LDLIBRARY"); print("-l" + name[3:].split(".so")[0])')

.PHONY: test site build

test:
	$(MOJO) run -I src tests/test_types.mojo
	$(MOJO) run -I src tests/test_router.mojo
	$(MOJO) run -I src tests/test_templates.mojo
	cd examples/site && $(MOJO) run -I ../../src test_site.mojo
	$(PYTHON) -m pytest tests/test_transport.py tests/test_render_site.py -q

site:
	$(PYTHON) tools/render_site.py --output examples/site/public/index.html --output docs/index.html

build: site
	mkdir -p dist
	$(MOJO) build -I src -I examples/site -Xlinker --no-as-needed -Xlinker $(PYTHON_LIB) examples/site/server.mojo -o dist/basicapi-site
