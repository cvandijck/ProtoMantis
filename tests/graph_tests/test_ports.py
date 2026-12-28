import numpy as np
import pytest

from protomantis.graph.ports import PortKind, PortType, convert_value, is_connectable, parse_array


@pytest.mark.parametrize(
    ('text', 'expected'),
    [
        ('0.5', 0.5),
        ('1, 2, 3', [1, 2, 3]),
        ('1 2 3; 4 5 6', [[1, 2, 3], [4, 5, 6]]),
    ],
)
def test_typed_array_keeps_its_shape(text: str, expected: object):
    np.testing.assert_array_equal(parse_array(text), expected)


def test_whole_numbers_can_be_a_shape():
    assert np.ones(parse_array('2, 3')).shape == (2, 3)


def test_text_is_not_an_array():
    with pytest.raises(ValueError):
        parse_array('one, two')


def test_vector_needs_three_numbers():
    with pytest.raises(ValueError):
        convert_value([1.0, 2.0], PortType(kind=PortKind.VECTOR))


def test_number_does_not_connect_to_geometry_of_another_class():
    geometry = PortType(kind=PortKind.OBJECT, object_class=np.ndarray)
    assert not is_connectable(source=PortType(kind=PortKind.NUMBER), target=geometry)
    assert is_connectable(source=geometry, target=geometry)
