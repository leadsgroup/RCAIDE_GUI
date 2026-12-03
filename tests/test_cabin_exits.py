# tests/test_cabin_exits.py
#
# Cabin exits survive the GUI: an aircraft JSON is loaded, its cabins go through the cabin widgets, and the
# cabins the widgets build carry the same exits as the vehicle RCAIDE loaded.
#
# Run with:  pytest tests/test_cabin_exits.py -v

import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtWidgets import QApplication
QT_APP = QApplication.instance() or QApplication(sys.argv)

import rcaide_io
from utilities import APP_DATA
from tabs.geometry.widgets.fuselages.cabin_widget import CabinWidget

AIRCRAFT_DIR = os.path.join(APP_DATA, 'aircraft')


def list_exits(cabin):
    """(class, exit type, tag, location, rating) of every exit of a cabin."""
    exits = []
    for cabin_class in cabin.classes:
        for cabin_exit in cabin_class.exits:
            exits.append((type(cabin_class).__name__, type(cabin_exit).__name__, cabin_exit.tag,
                          float(cabin_exit.percent_x_location), int(cabin_exit.passenger_rating)))
    return exits


def find_cabin_data(value):
    """Every list of GUI cabin dictionaries stored under a 'cabins' or 'side_cabins' key."""
    found = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ('cabins', 'side_cabins') and isinstance(item, list):
                found += item
            else:
                found += find_cabin_data(item)
    elif isinstance(value, list):
        for item in value:
            found += find_cabin_data(item)
    return found


@pytest.mark.parametrize('filename', ['Boeing_737_800.json', 'Boeing_747_100.json', 'BWB.json'])
def test_exits_through_cabin_widgets(filename):
    with open(os.path.join(AIRCRAFT_DIR, filename)) as file:
        rcaide_io.read_from_json(file.read(), source_dir=AIRCRAFT_DIR)

    # exits of the vehicle RCAIDE loaded, by cabin tag
    hosts = list(rcaide_io.vehicle.fuselages) + list(rcaide_io.vehicle.wings)
    loaded = {}
    for host in hosts:
        for container in ['cabins', 'side_cabins']:
            for cabin in getattr(host, container, []):
                loaded[cabin.tag] = list_exits(cabin)
    assert sum(len(exits) for exits in loaded.values()) > 0, 'the aircraft file holds no exits'

    # the same cabins rebuilt by the widgets
    cabin_data = find_cabin_data(rcaide_io.rcaide_vehicle)
    assert len(cabin_data) == len(loaded)
    for data in cabin_data:
        widget = CabinWidget(0, None, data, data.get('cabin_type', 'Regular'))
        saved_data, cabin = widget.get_data_values()
        assert list_exits(cabin) == loaded[cabin.tag]
        assert cabin.floor_level_exit_length > 0

        # and a second pass from what the widget saved
        widget = CabinWidget(0, None, saved_data, saved_data.get('cabin_type', 'Regular'))
        assert list_exits(widget.get_data_values()[1]) == loaded[cabin.tag]


def test_add_and_delete_exit():
    from tabs.geometry.widgets.fuselages.cabin_class_widget import CabinClassWidget
    widget = CabinClassWidget(0, None)
    widget.add_exit()
    widget.add_exit()
    second = widget.exits_layout.itemAt(1).widget()
    second.name_edit.setText('overwing_exit')
    second.exit_type_combo.setCurrentText('Type III')
    second.data_entry_widget.load_data({'Percent X Location': [0.4, 0]})
    widget.delete_exit(0)
    assert widget.exits_layout.count() == 1 and second.index == 0
