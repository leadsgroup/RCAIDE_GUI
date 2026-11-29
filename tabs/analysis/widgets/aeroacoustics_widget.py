# RCAIDE_GUI/tabs/analysis/widgets/aeroacoustics_widget.py

# Created: May 2023, M. Clarke
# ------------------------------------------------------------------------------
# Imports
# ------------------------------------------------------------------------------
# RCAIDE imports
import RCAIDE

# RCAIDE-GUI imports
from utilities import create_line_bar, Units, set_data
from tabs.analysis.widgets import AnalysisDataWidget
from common_widgets import DataEntryWidget

# PyQt imports
from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout, QComboBox

# ------------------------------------------------------------------------------
# Aeroacoustics Widget
# ------------------------------------------------------------------------------
class AeroacousticsWidget(AnalysisDataWidget):
    title        = "Acoustics"
    analysis_key = "aeroacoustics"

    _defaults = [
        {
            "Print Noise Output":                        [False,  0],
            "Mean Sea Level Altitude":                   [True,   0],
            "Aircraft Departure Location":               [[[0, 0, 0]], 0],
            "Aircraft Destination Location":             [[[0, 0, 0]], 0],
            "Microphone X Resolution":                   [100,    0],
            "Microphone Y Resolution":                   [100,    0],
            "Microphone Min X":                          [0,      0],
            "Microphone Max X":                          [5000,   0],
            "Microphone Min Y":                          [1e-6,   0],
            "Microphone Max Y":                          [450,    0],
            "Noise Hemisphere":                          [False,  0],
            "Noise Hemisphere Radius":                   [20,     0],
            "Noise Hemisphere Microphone Resolution":    [20,     0],
            "Noise Hemisphere Phi Upper Bound":          [180,    0],
            "Noise Hemisphere Phi Lower Bound":          [0,      0],
            "Noise Hemisphere Theta Upper Bound":        [360,    0],
            "Noise Hemisphere Theta Lower Bound":        [0,      0],
        },
        {
            "Flyover":                                   [False,  0],
            "Approach":                                  [False,  0],
            "Sideline":                                  [False,  0],
            "Sideline X Position":                       [0,      0],
            "Print Noise Output":                        [False,  0],
            "Mean Sea Level Altitude":                   [True,   0],
            "Aircraft Departure Location":               [[[0, 0, 0]], 0],
            "Aircraft Destination Location":             [[[0, 0, 0]], 0],
            "Microphone X Resolution":                   [100,    0],
            "Microphone Y Resolution":                   [100,    0],
            "Microphone Min X":                          [0,      0],
            "Microphone Max X":                          [5000,   0],
            "Microphone Min Y":                          [1e-6,   0],
            "Microphone Max Y":                          [450,    0],
            "Noise Hemisphere":                          [False,  0],
            "Noise Hemisphere Radius":                   [20,     0],
            "Noise Hemisphere Microphone Resolution":    [20,     0],
            "Noise Hemisphere Phi Upper Bound":          [180,    0],
            "Noise Hemisphere Phi Lower Bound":          [0,      0],
            "Noise Hemisphere Theta Upper Bound":        [360,    0],
            "Noise Hemisphere Theta Lower Bound":        [0,      0],
        },
    ]

    def __init__(self):
        super().__init__()

        self.analysis_selector = QComboBox()
        self.analysis_selector.addItems(self.analyses)
        self.analysis_selector.currentIndexChanged.connect(
            self.on_analysis_change)
        self.main_layout.addWidget(self.analysis_selector)

        self.data_entry_widget = DataEntryWidget(self.data_units_labels[0])
        self.main_layout.addWidget(self.data_entry_widget)

        self.data_entry_widget.load_data(self._defaults[0])
        self.main_layout.addWidget(create_line_bar())
        self.setLayout(self.main_layout)

    def on_analysis_change(self, index):
        assert self.main_layout is not None

        self.main_layout.removeWidget(self.data_entry_widget)
        self.data_entry_widget = DataEntryWidget(self.data_units_labels[index])
        self.data_entry_widget.load_data(self._defaults[index])
        # self.main_layout.addWidget(self.data_entry_widget)
        self.main_layout.insertWidget(
            self.main_layout.count() - 1, self.data_entry_widget)

    def create_analysis(self, vehicle):
        analysis_num = self.analysis_selector.currentIndex()
        if analysis_num == 0:
            aeroacoustics = RCAIDE.Framework.Analyses.Aeroacoustics.Semi_Empirical()
        else:
            aeroacoustics = RCAIDE.Framework.Analyses.Aeroacoustics.Physics_Based_Frequency_Domain()

        settings  = aeroacoustics.settings
        values_si = self.data_entry_widget.get_values_si()

        for data_unit_label in self.data_units_labels[analysis_num]:
            if len(data_unit_label) < 3:
                continue

            rcaide_label = data_unit_label[-1]
            user_label = data_unit_label[0]
            set_data(settings, rcaide_label, values_si[user_label][0])

        phi_upper_bound = values_si["Noise Hemisphere Phi Upper Bound"][0]
        phi_lower_bound = values_si["Noise Hemisphere Phi Lower Bound"][0]

        settings.noise_hemisphere_phi_angle_bounds = [
            phi_lower_bound, phi_upper_bound]

        theta_upper_bound = values_si["Noise Hemisphere Theta Upper Bound"][0]
        theta_lower_bound = values_si["Noise Hemisphere Theta Lower Bound"][0]

        settings.noise_hemisphere_theta_angle_bounds = [
            theta_lower_bound, theta_upper_bound]
 
        return aeroacoustics
    
    def settings_fields(self):
        # the hemisphere angle bounds have two fields each for one RCAIDE setting, and are handled below
        fields = self.data_units_labels[self.analysis_selector.currentIndex()]
        return [field for field in fields if len(field) == 3]

    def selection(self):
        return self.analysis_selector.currentIndex()

    def select_analysis(self, analysis):
        if type(analysis) is RCAIDE.Framework.Analyses.Aeroacoustics.Semi_Empirical:
            self.analysis_selector.setCurrentIndex(0)
        elif type(analysis) is RCAIDE.Framework.Analyses.Aeroacoustics.Physics_Based_Frequency_Domain:
            self.analysis_selector.setCurrentIndex(1)

    def load_analysis(self, analysis):
        super().load_analysis(analysis)
        bounds = {}
        phi    = analysis.settings.noise_hemisphere_phi_angle_bounds
        theta  = analysis.settings.noise_hemisphere_theta_angle_bounds
        if phi is not None:
            bounds["Noise Hemisphere Phi Lower Bound"]   = [phi[0], 0]
            bounds["Noise Hemisphere Phi Upper Bound"]   = [phi[1], 0]
        if theta is not None:
            bounds["Noise Hemisphere Theta Lower Bound"] = [theta[0], 0]
            bounds["Noise Hemisphere Theta Upper Bound"] = [theta[1], 0]
        self.data_entry_widget.load_data(bounds)
        self.mark_loaded()

    def write_changes(self, analysis):
        super().write_changes(analysis)
        values = self.form_values()
        loaded = self.loaded_values
        for angle in ("Phi", "Theta"):
            lower = "Noise Hemisphere " + angle + " Lower Bound"
            upper = "Noise Hemisphere " + angle + " Upper Bound"
            if values[lower][0] != loaded[lower][0] or values[upper][0] != loaded[upper][0]:
                analysis.settings["noise_hemisphere_" + angle.lower() + "_angle_bounds"] = [values[lower][0], values[upper][0]]

    data_units_labels = [
        [
            ("Print Noise Output", Units.Boolean, "print_noise_output"),
            ("Mean Sea Level Altitude", Units.Boolean, "mean_sea_level_altitude"),
            ("Aircraft Departure Location", Units.Position,
             "aircraft_departure_location"),
            ("Aircraft Destination Location", Units.Position,
             "aircraft_destination_location"),
            ("Microphone X Resolution", Units.Count, "microphone_x_resolution"),
            ("Microphone Y Resolution", Units.Count, "microphone_y_resolution"),
            # TODO ("Microphone X Stencil", Units.Length),
            # TODO ("Microphone Y Stencil", Units.Length),
            ("Microphone Min X", Units.Length, "microphone_min_x"),
            ("Microphone Max X", Units.Length, "microphone_max_x"),
            ("Microphone Min Y", Units.Length, "microphone_min_y"),
            ("Microphone Max Y", Units.Length, "microphone_max_y"),
            ("Noise Hemisphere", Units.Boolean, "noise_hemisphere"),
            ("Noise Hemisphere Radius", Units.Length, "noise_hemisphere_radius"),
            ("Noise Hemisphere Microphone Resolution", Units.Count,
             "noise_hemisphere_microphone_resolution"),
            ("Noise Hemisphere Phi Upper Bound", Units.Angle),
            ("Noise Hemisphere Phi Lower Bound", Units.Angle),
            ("Noise Hemisphere Theta Upper Bound", Units.Angle),
            ("Noise Hemisphere Theta Lower Bound", Units.Angle),
        ],
        [
            ("Flyover", Units.Boolean, "flyover"),
            ("Approach", Units.Boolean, "approach"),
            ("Sideline", Units.Boolean, "sideline"),
            ("Sideline X Position", Units.Boolean, "sideline_x_position"),
            ("Print Noise Output", Units.Boolean, "print_noise_output"),
            ("Mean Sea Level Altitude", Units.Boolean, "mean_sea_level_altitude"),
            ("Aircraft Departure Location", Units.Position,
             "aircraft_departure_location"),
            ("Aircraft Destination Location", Units.Position,
             "aircraft_destination_location"),
            ("Microphone X Resolution", Units.Count, "microphone_x_resolution"),
            ("Microphone Y Resolution", Units.Count, "microphone_y_resolution"),
            # TODO ("Microphone X Stencil", Units.Length),
            # TODO ("Microphone Y Stencil", Units.Length),
            ("Microphone Min X", Units.Length, "microphone_min_x"),
            ("Microphone Max X", Units.Length, "microphone_max_x"),
            ("Microphone Min Y", Units.Length, "microphone_min_y"),
            ("Microphone Max Y", Units.Length, "microphone_max_y"),
            ("Noise Hemisphere", Units.Boolean, "noise_hemisphere"),
            ("Noise Hemisphere Radius", Units.Length, "noise_hemisphere_radius"),
            ("Noise Hemisphere Microphone Resolution", Units.Count,
             "noise_hemisphere_microphone_resolution"),
            ("Noise Hemisphere Phi Upper Bound", Units.Angle),
            ("Noise Hemisphere Phi Lower Bound", Units.Angle),
            ("Noise Hemisphere Theta Upper Bound", Units.Angle),
            ("Noise Hemisphere Theta Lower Bound", Units.Angle),
        ]
    ]
    analyses = ["Semi Empirical", "Physics-Based"]
