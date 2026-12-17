import learning_loop
from so101 import JOINT_NAMES


def test_package_imports():
    assert learning_loop.__doc__
    assert len(JOINT_NAMES) == 6
