# RCAIDE_GUI/tabs/geometry/widgets/fuselages/cabin_exit_widget.py

# Created: Dec 2026, M. Clarke
# ------------------------------------------------------------------------------
# Imports
# ------------------------------------------------------------------------------
import RCAIDE
from PyQt6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy, QSpacerItem,
                             QVBoxLayout, QWidget, QComboBox)

from utilities import Units
from common_widgets import DataEntryWidget

# exit types of 14 CFR 25.807, in the order of the drop-down
exit_types = ["Type A", "Type B", "Type C", "Type I", "Type II", "Type III", "Type IV"]


class CabinExitWidget(QWidget):
    def __init__(self, index, on_delete, section_data=None):
        super().__init__()
        self.index = index
        self.on_delete = on_delete
        self.data_entry_widget: DataEntryWidget | None = None
        self.name_edit = QLineEdit(self)
        self.exit_type_combo = QComboBox()
        self.init_ui(section_data)

    def init_ui(self, section_data):
        main_layout = QVBoxLayout()

        # name, type and delete button on one row
        header_layout = QHBoxLayout()
        header_layout.addItem(QSpacerItem(120, 5, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum))
        header_layout.addWidget(QLabel("Exit Name: "))
        header_layout.addWidget(self.name_edit)
        self.exit_type_combo.addItems(exit_types)
        self.exit_type_combo.setFixedWidth(100)
        header_layout.addWidget(self.exit_type_combo)
        delete_button = QPushButton("Delete Exit")
        delete_button.setStyleSheet("color:#dbe7ff; font-weight:500; margin:0; padding:0;")
        delete_button.clicked.connect(self.delete_clicked)
        header_layout.addWidget(delete_button)
        main_layout.addLayout(header_layout)

        # location along the cabin class, 0 at its front and 1 at its rear
        self.data_entry_widget = DataEntryWidget([("Percent X Location", Units.Unitless)])
        main_layout.addWidget(self.data_entry_widget)

        if section_data:
            self.load_data_values(section_data)

        self.setLayout(main_layout)

    def create_rcaide_structure(self, data):
        Exits = RCAIDE.Library.Components.Fuselages.Cabins.Exits
        exit_classes = {"Type A": Exits.Type_A, "Type B": Exits.Type_B, "Type C": Exits.Type_C, "Type I": Exits.Type_I,
                        "Type II": Exits.Type_II, "Type III": Exits.Type_III, "Type IV": Exits.Type_IV}
        cabin_exit = exit_classes[data["exit_type"]]()
        cabin_exit.tag = data["Exit Name"]
        cabin_exit.percent_x_location = data["Percent X Location"][0]
        return cabin_exit

    def get_data_values(self):
        data = self.data_entry_widget.get_values()
        data_si = self.data_entry_widget.get_values_si()
        for values in [data, data_si]:
            values["Exit Name"] = self.name_edit.text()
            values["exit_type"] = self.exit_type_combo.currentText()
        cabin_exit = self.create_rcaide_structure(data_si)
        return data, cabin_exit

    def load_data_values(self, section_data):
        self.data_entry_widget.load_data(section_data)
        self.name_edit.setText(section_data.get("Exit Name", ""))
        if "exit_type" in section_data:
            self.exit_type_combo.setCurrentText(section_data["exit_type"])

    def delete_clicked(self):
        if self.on_delete:
            self.on_delete(self.index)
