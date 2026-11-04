import sys
import os
from importlib.abc import MetaPathFinder
from importlib.util import spec_from_file_location

class AppFUSEFinder(MetaPathFinder):
    """
    Ensures seamless module resolution across nested subpackages even on
    containerized/FUSE filesystems with delayed readdir cache updates.
    """
    def find_spec(self, fullname, path, target=None):
        if not fullname.startswith("app."):
            return None
        parts = fullname.split(".")
        backend_app = os.path.dirname(os.path.abspath(__file__))
        subpath = os.path.join(backend_app, *parts[1:])
        init_file = os.path.join(subpath, "__init__.py")
        py_file = subpath + ".py"
        if os.path.exists(init_file):
            spec = spec_from_file_location(fullname, init_file)
            spec.submodule_search_locations = [subpath]
            return spec
        elif os.path.exists(py_file):
            return spec_from_file_location(fullname, py_file)
        return None

if not any(isinstance(finder, AppFUSEFinder) for finder in sys.meta_path):
    sys.meta_path.insert(0, AppFUSEFinder())
