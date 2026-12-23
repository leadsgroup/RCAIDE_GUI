# RCAIDE_GUI/tabs/geometry/widgets/fuselages/cabin_class_widget.py

# Created: Dec 2025, M. Clarke
# ------------------------------------------------------------------------------
# Imports
# ------------------------------------------------------------------------------
import RCAIDE
import math
from PyQt6.QtWidgets import (QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QSizePolicy, QSpacerItem,
                             QVBoxLayout, QWidget, QFrame, QComboBox)

from utilities import Units, clear_layout
from common_widgets import DataEntryWidget
from tabs.geometry.widgets.fuselages.cabin_exit_widget import CabinExitWidget


class CabinClassWidget(QWidget):
    # Visible fields; preserve everything else.
    visible_data_keys = {
        "class_type",
        "exits",
        "Number of Passengers",
        "Number of Seats Abreast",
        "Number of Rows",
        "Number of Seats",
        "Seat Width",
        "Seat Arm Rest Width",
        "Seat Length",
        "Seat Pitch",
        "Aisle Width",
        "number_of_passengers",
        "number_of_seats_abrest",
        "number_of_seats_abreast",
        "number_of_rows",
        "number_of_seats",
        "seat_width",
        "seat_arm_rest_width",
        "seat_length",
        "seat_pitch",
        "aisle_width",
    }

    def __init__(self, index, on_delete, section_data=None):
        # Initializing the CabinClassWidget
        super().__init__()
        self.index = index
        self.on_delete = on_delete
        self.data_entry_widget: DataEntryWidget | None = None
        self.header_layout = QHBoxLayout()
        self.exits_layout = QVBoxLayout()
        # Hidden fields restored on save.
        self.preserved_data = {}
        self.init_ui(section_data)

    # noinspection DuplicatedCode
    def init_ui(self, section_data):
        main_layout = QVBoxLayout()
        # add spacing, buttons and drop down to header layout
        spacer_left = QSpacerItem(80, 5, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        self.header_layout.addItem(spacer_left)
        self.header_layout.addWidget(QLabel("Class Type: "))
        self.class_type_combo = QComboBox()
        #list of types of "classes" for cabins
        self.class_type_combo.addItems(["Economy", "Business", "First"])
        self.header_layout.addWidget(self.class_type_combo)
        self.header_layout.addItem(QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
        #adding delete button
        delete_btn = QPushButton("Delete Class")
        delete_btn.setStyleSheet("color:#dbe7ff; font-weight:500; margin:0; padding:0;")
        delete_btn.clicked.connect(self.delete_clicked)
        self.header_layout.addWidget(delete_btn)
        main_layout.addLayout(self.header_layout)

        # List of data labels
        self.data_units_labels = [
            ("Number of Passengers", Units.Count),
            ("Number of Seats Abreast", Units.Count),
            ("Number of Rows", Units.Count),
            ("Number of Seats", Units.Count),
            ("Seat Width", Units.Length),
            ("Seat Arm Rest Width", Units.Length),
            ("Seat Length", Units.Length),
            ("Seat Pitch", Units.Length),
            ("Aisle Width", Units.Length)
        ]

        self.data_entry_widget = DataEntryWidget(self.data_units_labels)
      
        #adding data entry widget (labels) to main layout
        main_layout.addWidget(self.data_entry_widget)

        # exit pairs of the class
        exits_header_layout = QHBoxLayout()
        exits_header_layout.addItem(QSpacerItem(80, 5, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum))
        exits_header_layout.addWidget(QLabel("<b>Exits</b>"))
        add_exit_button = QPushButton("Add Exit")
        add_exit_button.setStyleSheet("color:#dbe7ff; font-weight:500; margin:0; padding:0;")
        add_exit_button.clicked.connect(self.add_exit)
        exits_header_layout.addWidget(add_exit_button)
        exits_header_layout.addItem(QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))
        main_layout.addLayout(exits_header_layout)
        main_layout.addLayout(self.exits_layout)

        # Add horizontal bar
        line_bar = QFrame()
        line_bar.setFrameShape(QFrame.Shape.HLine)
        line_bar.setFrameShadow(QFrame.Shadow.Sunken)
        main_layout.addWidget(line_bar)
        #loading data if provided
        if section_data:
            self.load_data_values(section_data)

        self.setLayout(main_layout)

    def add_exit(self):
        widget = CabinExitWidget(self.exits_layout.count(), self.delete_exit)
        self.exits_layout.addWidget(widget)

    def delete_exit(self, index):
        item = self.exits_layout.itemAt(index)
        if item and item.widget():
            widget = item.widget()
            self.exits_layout.removeWidget(widget)
            widget.deleteLater()
        for i in range(self.exits_layout.count()):
            self.exits_layout.itemAt(i).widget().index = i

    def create_rcaide_structure(self, data):
        #creating the correct class type based on user selection
        class_type = data.get("class_type", self.class_type_combo.currentText())
        if class_type == "Economy":
            classtype = RCAIDE.Library.Components.Fuselages.Cabins.Classes.Economy()
        elif class_type == "Business":
            classtype = RCAIDE.Library.Components.Fuselages.Cabins.Classes.Business()
        elif class_type == "First":
            classtype = RCAIDE.Library.Components.Fuselages.Cabins.Classes.First()
        else:
            classtype = RCAIDE.Library.Components.Fuselages.Cabins.Classes.Economy()
            #economy is default

        #setting all values from data entry to the rcaide structure
        classtype.number_of_passengers = int(data["Number of Passengers"][0])
        seats_abreast = int(data["Number of Seats Abreast"][0])
        number_of_rows = int(data["Number of Rows"][0])
        number_of_seats = int(data["Number of Seats"][0])
        # Infer missing seat/row counts for LOPA.
        if number_of_seats <= 0 and seats_abreast > 0 and number_of_rows > 0:
            number_of_seats = seats_abreast * number_of_rows
        if number_of_rows <= 0 and seats_abreast > 0 and number_of_seats > 0:
            number_of_rows = math.ceil(number_of_seats / seats_abreast)
        if seats_abreast > 0 and number_of_seats > seats_abreast * number_of_rows:
            number_of_rows = math.ceil(number_of_seats / seats_abreast)
        # RCAIDE/LOPA reads `abrest`; keep both spellings.
        classtype.number_of_seats_abrest = seats_abreast
        classtype.number_of_seats_abreast = seats_abreast
        classtype.number_of_rows = number_of_rows
        classtype.number_of_seats = number_of_seats
        classtype.seat_width = data["Seat Width"][0]
        classtype.seat_arm_rest_width = data["Seat Arm Rest Width"][0]
        classtype.seat_length = data["Seat Length"][0]
        classtype.seat_pitch = data["Seat Pitch"][0]
        classtype.aisle_width = data["Aisle Width"][0]

        # Restore hidden RCAIDE fields.
        for key, value in data.items():
            if key not in self.visible_data_keys:
                setattr(classtype, key, self._unwrap_value(value))

        return classtype

    @staticmethod
    def _unwrap_value(value):
        if (
            isinstance(value, list)
            and len(value) == 2
            and isinstance(value[1], int)
            and not isinstance(value[1], bool)
        ):
            return value[0]
        return value

    def get_data_values(self):
        #getting data from data entry widget
        data = self.data_entry_widget.get_values()
        data_si = self.data_entry_widget.get_values_si()
        selected_type = self.class_type_combo.currentText()
        #setting class type in data
        data_si["class_type"] = selected_type
        data["class_type"] = selected_type
        # Preserve hidden fields in both data forms.
        data.update(self.preserved_data)
        data_si.update(self.preserved_data)
        classtype = self.create_rcaide_structure(data_si)
        # exits are components appended to the class
        data["exits"] = []
        for i in range(self.exits_layout.count()):
            exit_data, cabin_exit = self.exits_layout.itemAt(i).widget().get_data_values()
            data["exits"].append(exit_data)
            classtype.append_exit(cabin_exit)
        data["Number of Rows"] = [classtype.number_of_rows, 0]
        data["Number of Seats"] = [classtype.number_of_seats, 0]
        data_si["Number of Rows"] = [classtype.number_of_rows, 0]
        data_si["Number of Seats"] = [classtype.number_of_seats, 0]
        return data, classtype

    def load_data_values(self, section_data):
        #loading data into data entry widget and setting class type
        # Save hidden fields for round-trip.
        self.preserved_data = {
            key: value
            for key, value in section_data.items()
            if key not in self.visible_data_keys
        }
        self.data_entry_widget.load_data(section_data)
        if "class_type" in section_data:
            self.class_type_combo.setCurrentText(section_data["class_type"])
        clear_layout(self.exits_layout)
        for exit_data in section_data.get("exits", []):
            self.exits_layout.addWidget(CabinExitWidget(self.exits_layout.count(), self.delete_exit, exit_data))

    def delete_clicked(self):
        #calling on_delete callback when delete button is pressed
        if self.on_delete:
            self.on_delete(self.index)
