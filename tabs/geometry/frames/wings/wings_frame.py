# RCAIDE_GUI/tabs/geometry/frames/wings/wings_frame.py
# 
# Created:  Dec 2025, M. Clarke 

# ----------------------------------------------------------------------------------------------------------------------
#  IMPORT
# ---------------------------------------------------------------------------------------------------------------------- 
 # RCAIDE imports 
import RCAIDE

# PyQT Imports 
from PyQt6.QtCore import Qt 
from PyQt6.QtWidgets import QWidget, QPushButton, QLineEdit, QSizePolicy, QVBoxLayout,\
  QHBoxLayout, QLabel, QFrame, QScrollArea, QSpacerItem, QComboBox
 
# RCAIDE GUI imports 
from tabs.geometry.frames import GeometryFrame
from tabs.geometry.widgets import WingCSWidget, WingSectionWidget, CabinWidget
from utilities import show_popup, create_line_bar, Units, create_scroll_area, set_data, get_path_value, clear_layout
from common_widgets import DataEntryWidget

# ---------------------------------------------------------------------------------------------------------------------- 
#  Wing Frame 
# ----------------------------------------------------------------------------------------------------------------------
class WingsFrame(GeometryFrame):

    # wing box structure used by the aerostructural analysis
    structural_units_labels = [
        ("Front Spar Web Thickness", Units.Length, "structural.front_spar.web_thickness"),
        ("Rear Spar Web Thickness", Units.Length, "structural.rear_spar.web_thickness"),
        ("Front Spar Cap Width", Units.Length, "structural.front_spar.cap_width"),
        ("Rear Spar Cap Width", Units.Length, "structural.rear_spar.cap_width"),
        ("Front Spar Cap Thickness", Units.Length, "structural.front_spar.cap_thickness"),
        ("Rear Spar Cap Thickness", Units.Length, "structural.rear_spar.cap_thickness"),
        ("Top Skin Thickness", Units.Length, "structural.top_skin.thickness"),
        ("Bottom Skin Thickness", Units.Length, "structural.bottom_skin.thickness"),
        ("Top Skin Stringer Smeared Thickness", Units.Length, "structural.top_skin.stringer_smeared_thickness"),
        ("Bottom Skin Stringer Smeared Thickness", Units.Length, "structural.bottom_skin.stringer_smeared_thickness"),
        ("Rib Spacing", Units.Length, "structural.rib.spacing"),
        ("Rib Thickness", Units.Length, "structural.rib.thickness"),
    ]

    # materials that carry the stiffness and strength properties the beam model reads
    structural_materials = ["Aluminum 7075 Alloy", "Aluminum 2024 Alloy", "Aluminum 2219 Alloy", "Aluminum 6061 Alloy",
                            "Carbon Fiber Reinforced Polymer"]
    spar_types = ["Rectangular", "I Beam", "C Channel"]

    def __init__(self):
        """Create a frame for entering wing data."""
        super(WingsFrame, self).__init__()
        self.data_entry_widget: DataEntryWidget | None = None

        self.cabin_widgets = []
        self.side_cabin_widgets = []

        create_scroll_area(self)

        assert self.main_layout is not None
        self.main_layout.addWidget(QLabel("<b>Wings</b>"))
        self.main_layout.addWidget(create_line_bar())
 
        self.add_name_layout()
        self.add_wing_type()        

        # List of data labels
        self.data_units_labels = [
            ("Spans Projected", Units.Length, "spans.projected"),
            ("Reference Area", Units.Area, "areas.reference"),
            ("Wetted Area", Units.Area, "areas.wetted"),
            ("Root Chord", Units.Length, "chords.root"),
            ("Tip Chord", Units.Length, "chords.tip"),
            ("Mean Aerodynamic Chord", Units.Length, "chords.mean_aerodynamic"),
            ("Quarter Chord Sweep Angle", Units.Angle, "sweeps.quarter_chord"),
            ("Leading Edge Sweep Angle", Units.Angle, "sweeps.leading_edge"),
            ("Root Chord Twist Angle", Units.Angle, "twists.root"),
            ("Tip Chord Twist Angle", Units.Angle, "twists.tip"),
            ("Taper", Units.Unitless, "taper"),
            ("Dihedral", Units.Angle, "dihedral"),
            ("Aspect Ratio", Units.Unitless, "aspect_ratio"),
            ("Thickness to Chord", Units.Unitless, "thickness_to_chord"),
            ("Aerodynamic Center", Units.Position, "aerodynamic_center"),
            ("Origin", Units.Position, "origin"),
            ("Vertical", Units.Boolean, "vertical"),
            ("X-Y Plane Symmetric", Units.Boolean, "xy_plane_symmetric"),
            ("High Lift", Units.Boolean, "high_lift"),
            ("X-Z Plane Symmetric", Units.Boolean, "xz_plane_symmetric"),
            ("T-Tail", Units.Boolean, "t_tail"),
            ("Y-Z Plane Symmetric", Units.Boolean, "yz_plane_symmetric"),
            ("Dynamic Pressure Ratio", Units.Unitless, "dynamic_pressure_ratio"),
            ("Exposed Root Chord Offset", Units.Unitless,
             "exposed_root_chord_offset")
        ]

        # Add the data entry widget to the main layout
        self.data_entry_widget = DataEntryWidget(self.data_units_labels)

        # Computed fields must update BEFORE auto-save reads them.
        self.data_entry_widget.data_changed.connect(self._update_computed_fields)
        self.wire_auto_save(self.data_entry_widget)

        # Mark Taper and Aspect Ratio as read-only computed outputs.
        for key in ("Taper", "Aspect Ratio"):
            field, unit_picker = self.data_entry_widget.data_fields[key]
            field.setReadOnly(True)
            field.setStyleSheet("background: transparent; color: #8899bb; border: 1px dashed #44556a;")
            unit_picker.setEnabled(False)

        self.main_layout.addWidget(self.data_entry_widget)
        self.main_layout.addWidget(create_line_bar())

        self.add_structure_layout()

        # Add the sections layout to the main layout
        self.wing_sections_layout = QVBoxLayout()
        self.main_layout.addLayout(self.wing_sections_layout)

        self.wing_cs_layout = QVBoxLayout()
        self.main_layout.addWidget(create_line_bar())
        # self.main_layout.addWidget(QLabel("Control Surfaces"))
        self.main_layout.addLayout(self.wing_cs_layout)

        self.cabins_layout = QVBoxLayout()
        self.main_layout.addLayout(self.cabins_layout)

        self.side_cabins_layout = QVBoxLayout()
        self.main_layout.addLayout(self.side_cabins_layout)

        self.main_layout.addWidget(create_line_bar())

        self.add_buttons_layout()

        # Adds scroll function
        self.main_layout.addItem(QSpacerItem(
            20, 40, QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Expanding))

    def add_name_layout(self):
        assert self.main_layout is not None

        name_layout = QHBoxLayout()
        spacer_left = QSpacerItem(
            50, 5, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        spacer_right = QSpacerItem(
            200, 5, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        self.name_line_edit = QLineEdit(self)
        name_layout.addItem(spacer_left)
        name_layout.addWidget(QLabel("Name: "))
        name_layout.addWidget(self.name_line_edit)
        name_layout.addItem(spacer_right)
        self.main_layout.addLayout(name_layout)
        

    def add_wing_type(self):
        wing_type_label = QLabel("Wing Type: ")
        wing_type_layout = QHBoxLayout()
        spacer_left = QSpacerItem(
            50, 5, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        spacer_right = QSpacerItem(
            200, 5, QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Minimum)
        wing_type_layout.addItem(spacer_left)
        wing_type_layout.addWidget(wing_type_label)
        self.wing_type_combo = QComboBox()
        self.wing_type_combo.addItems(["Select Wing Type", "All Moving Surface", "Blended Wing Body", "Horizontal Tail", "Main Wing", "Stabilator", "Vertical Tail","Vertical Tail All Moving",  "Wing"])
        self.wing_type_combo.setFixedWidth(600)
        wing_type_layout.addWidget(self.wing_type_combo, alignment=Qt.AlignmentFlag.AlignCenter)
        wing_type_layout.addItem(spacer_right)

        assert self.main_layout is not None
        self.main_layout.addLayout(wing_type_layout)        

    def add_structure_layout(self):
        """Add the wing box structure inputs: material, spar types and thicknesses."""
        assert self.main_layout is not None
        self.main_layout.addWidget(QLabel("<b>Wing Box Structure</b>"))

        self.material_combo = QComboBox()
        self.material_combo.addItems(self.structural_materials)
        self.front_spar_type_combo = QComboBox()
        self.front_spar_type_combo.addItems(self.spar_types)
        self.rear_spar_type_combo = QComboBox()
        self.rear_spar_type_combo.addItems(self.spar_types)

        combo_layout = QHBoxLayout()
        combo_layout.addWidget(QLabel("Material: "))
        combo_layout.addWidget(self.material_combo)
        combo_layout.addWidget(QLabel("Front Spar Type: "))
        combo_layout.addWidget(self.front_spar_type_combo)
        combo_layout.addWidget(QLabel("Rear Spar Type: "))
        combo_layout.addWidget(self.rear_spar_type_combo)
        combo_layout.addStretch()
        self.main_layout.addLayout(combo_layout)

        self.structural_entry_widget = DataEntryWidget(self.structural_units_labels)
        self.main_layout.addWidget(self.structural_entry_widget)
        self.main_layout.addWidget(create_line_bar())

        self.load_default_structure()

        self.wire_auto_save(self.structural_entry_widget)
        self.material_combo.currentIndexChanged.connect(self._on_auto_save)
        self.front_spar_type_combo.currentIndexChanged.connect(self._on_auto_save)
        self.rear_spar_type_combo.currentIndexChanged.connect(self._on_auto_save)

    def load_default_structure(self):
        """Fill the wing box structure inputs with the values of a new RCAIDE wing."""
        self.load_structure(self.structure_to_ui(RCAIDE.Library.Components.Wings.Wing().structural))

    def load_structure(self, data):
        """Load the wing box structure inputs. Saving is held off while the three selectors are set."""
        self.structural_entry_widget.load_data(data)
        for combo, key in [(self.material_combo, "Structural Material"),
                           (self.front_spar_type_combo, "Front Spar Type"),
                           (self.rear_spar_type_combo, "Rear Spar Type")]:
            if key not in data:
                continue
            combo.blockSignals(True)
            # a material or spar type outside the list is kept as its own entry
            if combo.findText(data[key]) < 0:
                combo.addItem(data[key])
            combo.setCurrentText(data[key])
            combo.blockSignals(False)

    @classmethod
    def structure_to_ui(cls, structural):
        """Wing box structure inputs of the form, read from a wing's structural data or its saved dictionary."""
        data = {}
        for user_label, units, rcaide_label in cls.structural_units_labels:
            value = get_path_value({"structural": structural}, rcaide_label)
            if value is not None:
                data[user_label] = [value, 0]

        # the material is a saved dictionary with its class name, or the RCAIDE material itself
        material = structural.get("material")
        if material is not None and "__type__" in material:
            data["Structural Material"] = material["__type__"].rsplit(".", 1)[-1].replace("_", " ")
        elif material is not None and type(material).__module__.startswith("RCAIDE"):
            data["Structural Material"] = type(material).__name__.replace("_", " ")

        for key, spar in [("Front Spar Type", "front_spar"), ("Rear Spar Type", "rear_spar")]:
            spar_type = get_path_value(structural, spar + ".type")
            if spar_type is not None:
                data[key] = spar_type.replace("_", " ")
        return data

    # noinspection PyUnresolvedReferences
    def add_buttons_layout(self):
        """Add the save, delete, and new buttons to the layout."""
        new_section_button = QPushButton("Add Wing Segment", self)
        new_section_button.setStyleSheet("color:#dbe7ff; font-weight:500; margin:0; padding:0;")
        new_cs_button = QPushButton("Add Control Surface", self)
        new_cs_button.setStyleSheet("color:#dbe7ff; font-weight:500; margin:0; padding:0;")
        new_cabin_button = QPushButton("Add Cabin", self)
        new_cabin_button.setStyleSheet("color:#dbe7ff; font-weight:500; margin:0; padding:0;")
        new_side_cabin_button = QPushButton("Add Side Cabin", self)
        new_side_cabin_button.setStyleSheet("color:#dbe7ff; font-weight:500; margin:0; padding:0;")
        save_button = QPushButton("Save Data", self)
        save_button.setStyleSheet("color:#dbe7ff; font-weight:500; margin:0; padding:0;")
        delete_button = QPushButton("Delete Data", self)
        delete_button.setStyleSheet("color:#dbe7ff; font-weight:500; margin:0; padding:0;")
        new_button = QPushButton("New Wing Structure", self)
        new_button.setStyleSheet("color:#dbe7ff; font-weight:500; margin:0; padding:0;")

        new_section_button.clicked.connect(self.add_wing_section)
        new_cs_button.clicked.connect(self.add_control_surface)
        new_cabin_button.clicked.connect(self.add_regular_cabin)
        new_side_cabin_button.clicked.connect(self.add_side_cabin)
        save_button.clicked.connect(self.save_data)
        delete_button.clicked.connect(self.delete_data)
        new_button.clicked.connect(self.create_new_structure)

        buttons_layout = QHBoxLayout()
        buttons_layout.addWidget(new_section_button)
        buttons_layout.addWidget(new_cs_button)
        buttons_layout.addWidget(new_cabin_button)
        buttons_layout.addWidget(new_side_cabin_button)
        buttons_layout.addWidget(save_button)
        buttons_layout.addWidget(delete_button)
        buttons_layout.addWidget(new_button)

        assert self.main_layout is not None
        self.main_layout.addLayout(buttons_layout)

    def _update_computed_fields(self):
        """Recompute Taper and Aspect Ratio from the current input field values."""
        assert self.data_entry_widget is not None
        fields = self.data_entry_widget.data_fields

        # Taper = tip_chord / root_chord  (SI values, so units cancel correctly)
        try:
            root_le, root_up = fields["Root Chord"]
            tip_le,  tip_up  = fields["Tip Chord"]
            root_si = root_up.apply_unit(float(root_le.text())) if root_le.text() else None
            tip_si  = tip_up.apply_unit(float(tip_le.text()))   if tip_le.text()  else None
            if root_si and tip_si is not None and root_si != 0:
                fields["Taper"][0].setText(f"{tip_si / root_si:.6g}")
            else:
                fields["Taper"][0].setText("")
        except (ValueError, ZeroDivisionError):
            fields["Taper"][0].setText("")

        # Aspect Ratio = spans.projected² / areas.reference  (both in SI)
        try:
            span_le, span_up = fields["Spans Projected"]
            area_le, area_up = fields["Reference Area"]
            span_si = span_up.apply_unit(float(span_le.text())) if span_le.text() else None
            area_si = area_up.apply_unit(float(area_le.text())) if area_le.text() else None
            if span_si is not None and area_si and area_si != 0:
                fields["Aspect Ratio"][0].setText(f"{span_si ** 2 / area_si:.6g}")
            else:
                fields["Aspect Ratio"][0].setText("")
        except (ValueError, ZeroDivisionError):
            fields["Aspect Ratio"][0].setText("")

    # noinspection DuplicatedCode
    def save_data(self):
        """Call the save function and pass the entered data to it."""
        entered_data, wing = self.get_data_values()
        if self.save_function:
            if self.index >= 0:
                # Existing wing edits must replace the current RCAIDE wing,
                # not append another one or rebuild through a stale frame.
                self.index = self.save_function(
                    tab_index=self.tab_index, index=self.index,
                    vehicle_component=wing, data=entered_data, persist=True)
                return
            else:
                self.index = self.save_function(
                    tab_index=self.tab_index, vehicle_component=wing, data=entered_data, new=True, persist=True)

            show_popup("Data Saved!", self)

    def add_wing_section(self):
        self.wing_sections_layout.addWidget(WingSectionWidget(
            self.wing_sections_layout.count(), self.delete_wing_section))

    def delete_wing_section(self, index):
        item = self.wing_sections_layout.itemAt(index)
        assert item is not None
        widget = item.widget()
        assert widget is not None and isinstance(widget, WingSectionWidget)

        widget.deleteLater()
        self.wing_sections_layout.removeWidget(widget)
        self.wing_sections_layout.update()

        for i in range(index, self.wing_sections_layout.count()):
            item = self.wing_sections_layout.itemAt(i)
            if item is None:
                continue

            widget = item.widget()
            if widget is not None and isinstance(widget, WingSectionWidget):
                widget.index = i

    def add_control_surface(self):
        self.wing_cs_layout.addWidget(WingCSWidget(
            self.wing_cs_layout.count(), self.delete_control_surface))

    def delete_control_surface(self, index):
        item = self.wing_cs_layout.itemAt(index)
        assert item is not None
        widget = item.widget()
        assert widget is not None and isinstance(widget, WingCSWidget)

        widget.deleteLater()
        self.wing_cs_layout.removeWidget(widget)
        self.wing_cs_layout.update()

        for i in range(index, self.wing_cs_layout.count()):
            item = self.wing_cs_layout.itemAt(i)
            if item is None:
                continue

            widget = item.widget()
            if widget is not None and isinstance(widget, WingCSWidget):
                widget.index = i

    def add_regular_cabin(self, data=None):
        widget = CabinWidget(len(self.cabin_widgets), self.delete_regular_cabin, data, cabin_type="Regular")
        self.cabin_widgets.append(widget)
        self.cabins_layout.addWidget(widget)
    
    def delete_regular_cabin(self, index):
        if 0 <= index < len(self.cabin_widgets):
            widget = self.cabin_widgets[index]
            self.cabins_layout.removeWidget(widget)
            widget.deleteLater()
            self.cabin_widgets.pop(index)
            for i in range(index, len(self.cabin_widgets)):
                self.cabin_widgets[i].index = i

    def add_side_cabin(self, data=None):
        widget = CabinWidget(len(self.side_cabin_widgets), self.delete_side_cabin, data, cabin_type="Side")
        self.side_cabin_widgets.append(widget)
        self.side_cabins_layout.addWidget(widget)

    def delete_side_cabin(self, index):
        if 0 <= index < len(self.side_cabin_widgets):
            widget = self.side_cabin_widgets[index]
            self.side_cabins_layout.removeWidget(widget)
            widget.deleteLater()
            self.side_cabin_widgets.pop(index)
            for i in range(index, len(self.side_cabin_widgets)):
                self.side_cabin_widgets[i].index = i

    # TODO: Implement proper deletion of data
    def delete_data(self):
        pass

    def create_new_structure(self):
        """Create a new wing structure."""
        # # Clear the main data values
        # assert self.data_entry_widget is not None and self.name_line_edit is not None
        self.data_entry_widget.clear_values()
        self.load_default_structure()
        self.name_line_edit.clear()
        clear_layout(self.wing_sections_layout)
        clear_layout(self.wing_cs_layout)
        clear_layout(self.cabins_layout)
        self.cabin_widgets.clear()
        clear_layout(self.side_cabins_layout)
        self.side_cabin_widgets.clear()

        # # Clear the wing sections
        # for i in range(self.wing_sections_layout.count()):
        #     item = self.wing_sections_layout.itemAt(i)
        #     assert item is not None
        #     widget = item.widget()
        #     assert widget is not None and isinstance(widget, WingSectionWidget)
        #     widget.deleteLater()

        # self.wing_sections_layout.update()

        # # Clear the control surfaces
        # for i in range(self.wing_cs_layout.count()):
        #     item = self.wing_cs_layout.itemAt(i)
        #     assert item is not None
        #     widget = item.widget()
        #     assert widget is not None and isinstance(widget, WingCSWidget)

        #     widget.deleteLater()
        # self.wing_cs_layout.update()


        self.index = -1

    def create_rcaide_structure(self):
        assert self.data_entry_widget is not None
        data = self.data_entry_widget.get_values_si()
        data["name"] = self.name_line_edit.text() 

        selected_wing_type = self.wing_type_combo.currentText()
        if selected_wing_type == "All Moving Surface": 
            wing = RCAIDE.Library.Components.Wings.All_Moving_Surface()
        elif selected_wing_type ==  "Blended Wing Body": 
            wing = RCAIDE.Library.Components.Wings.Blended_Wing_Body()
        elif selected_wing_type == "Horizontal Tail": 
            wing = RCAIDE.Library.Components.Wings.Horizontal_Tail()
        elif selected_wing_type == "Main Wing": 
            wing = RCAIDE.Library.Components.Wings.Main_Wing()
        elif selected_wing_type == "Stabilator": 
            wing = RCAIDE.Library.Components.Wings.Stabilator()
        elif selected_wing_type == "Vertical Tail": 
            wing = RCAIDE.Library.Components.Wings.Vertical_Tail()
        elif selected_wing_type == "Vertical Tail All Moving": 
            wing = RCAIDE.Library.Components.Wings.Vertical_Tail_All_Moving()
        elif selected_wing_type == "Wing": 
            wing = RCAIDE.Library.Components.Wings.Wing() 
        else:
            wing = RCAIDE.Library.Components.Wings.Main_Wing()

        # assign wing name 

        wing.tag = data["name"]
        
        # assign wing properties
        for data_unit_label in self.data_units_labels:
            rcaide_label = data_unit_label[-1]
            user_label   = data_unit_label[0]
            set_data(wing, rcaide_label, data[user_label][0])

        # Always recompute derived properties from primary inputs so they are
        # never out of sync with what the user actually entered.
        try:
            if wing.chords.root and wing.chords.root != 0:
                wing.taper = wing.chords.tip / wing.chords.root
        except Exception:
            pass
        try:
            if wing.areas.reference and wing.areas.reference != 0:
                wing.aspect_ratio = wing.spans.projected ** 2 / wing.areas.reference
        except Exception:
            pass
        
        wing.aerodynamic_center = data["Aerodynamic Center"][0][0]

        # assign wing box structure, leaving the RCAIDE value where a field is empty
        structure = self.structural_entry_widget.get_values_si()
        for user_label, units, rcaide_label in self.structural_units_labels:
            if structure[user_label][0] is not None:
                set_data(wing, rcaide_label, structure[user_label][0])
        material_class                  = getattr(RCAIDE.Library.Attributes.Materials, self.material_combo.currentText().replace(" ", "_"))
        wing.structural.material        = material_class()
        wing.structural.front_spar.type = self.front_spar_type_combo.currentText().replace(" ", "_")
        wing.structural.rear_spar.type  = self.rear_spar_type_combo.currentText().replace(" ", "_")

        for i in range(self.wing_sections_layout.count()):
            item = self.wing_sections_layout.itemAt(i)
            if item is None:
                continue

            widget = item.widget()
            if widget is not None and isinstance(widget, WingSectionWidget):
                _, wing_section = widget.get_data_values()
                wing.append_segment(wing_section)

        for i in range(self.wing_cs_layout.count()):
            item = self.wing_cs_layout.itemAt(i)
            if item is None:
                continue

            widget = item.widget()
            if widget is not None and isinstance(widget, WingCSWidget):
                _, cs = widget.get_data_values()
                if cs is not None:
                    wing.append_control_surface(cs)
 
        return wing

    def get_data_values(self):
        """Retrieve the entered data values from the text fields."""
        assert self.data_entry_widget is not None and self.name_line_edit is not None
        data = self.data_entry_widget.get_values()
        data["name"] = self.name_line_edit.text()
        data["wing_type"] = self.wing_type_combo.currentText()
        data.update(self.structural_entry_widget.get_values())
        data["Structural Material"] = self.material_combo.currentText()
        data["Front Spar Type"]     = self.front_spar_type_combo.currentText()
        data["Rear Spar Type"]      = self.rear_spar_type_combo.currentText()
        wing = self.create_rcaide_structure()

        data["sections"] = []
        for i in range(self.wing_sections_layout.count()):
            item = self.wing_sections_layout.itemAt(i)
            if item is None:
                continue

            widget = item.widget()
            if widget is not None and isinstance(widget, WingSectionWidget):
                # create_rcaide_structure already added the segment to wing.
                section_data, _ = widget.get_data_values()
                data["sections"].append(section_data)

        data["control_surfaces"] = []
        for i in range(self.wing_cs_layout.count()):
            item = self.wing_cs_layout.itemAt(i)
            if item is None:
                continue

            widget = item.widget()
            if widget is not None and isinstance(widget, WingCSWidget):
                # create_rcaide_structure already added valid control surfaces.
                cs_data, _ = widget.get_data_values()
                data["control_surfaces"].append(cs_data)
        
        data["cabins"] = []
        if not hasattr(wing, "cabins"):
            wing.cabins = RCAIDE.Library.Components.Fuselages.Cabins.Cabin.Container()
        for widget in self.cabin_widgets:
            cabin_data, cabin_object = widget.get_data_values()
            data["cabins"].append(cabin_data)
            wing.cabins.append_cabin(cabin_object)
        
        data["side_cabins"] = []
        if not hasattr(wing, "side_cabins"):
            wing.side_cabins = RCAIDE.Library.Components.Fuselages.Cabins.Side_Cabin.Container()
        for widget in self.side_cabin_widgets:
            cabin_data, cabin_object = widget.get_data_values()
            data["side_cabins"].append(cabin_data)
            wing.side_cabins.append_side_cabin(cabin_object)
            

        return data, wing

    def load_data(self, data, index):
        """Load the data into the widgets.

        Args:
            data: The data to be loaded into the widgets.py
            index: The index of the data in the list.
        """
        assert self.data_entry_widget is not None and self.name_line_edit is not None
        self.data_entry_widget.load_data(data)

        # start from a new wing's structure so nothing is carried over from the last wing shown
        self.load_default_structure()
        self.load_structure(data)

        if "wing_type" in data:
            self.wing_type_combo.setCurrentText(data["wing_type"])
        else:
            self.wing_type_combo.setCurrentIndex(0)

        clear_layout(self.wing_sections_layout)
        clear_layout(self.wing_cs_layout)
        clear_layout(self.cabins_layout)
        # The widget lists are separate from the Qt layouts; clear both so
        # switching wings cannot carry stale sub-widgets into the next save.
        self.cabin_widgets.clear()
        clear_layout(self.side_cabins_layout)
        self.side_cabin_widgets.clear()
        
        for section in data["sections"]:
            self.wing_sections_layout.addWidget(WingSectionWidget(
                self.wing_sections_layout.count(), self.delete_wing_section, section))

        for section in data["control_surfaces"]:
            self.wing_cs_layout.addWidget(WingCSWidget(
                self.wing_cs_layout.count(), self.delete_control_surface, section))
            
        if isinstance(data.get("cabins"), list):
            for cabin_data in data["cabins"]:
                self.add_regular_cabin(cabin_data)
        
        if isinstance(data.get("side_cabins"), list):
            for cabin_data in data["side_cabins"]:
                self.add_side_cabin(cabin_data)

        self.name_line_edit.setText(data["name"])
        self.index = index
