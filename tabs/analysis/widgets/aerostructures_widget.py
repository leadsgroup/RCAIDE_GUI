# RCAIDE_GUI/tabs/analysis/widgets/aerostructures_widget.py

# Created: Nov 2026, M. Clarke
# ------------------------------------------------------------------------------
# Imports
# ------------------------------------------------------------------------------
import RCAIDE

from tabs.analysis.widgets.analysis_data_widget import AnalysisDataWidget
from utilities import create_line_bar, Units
from common_widgets import DataEntryWidget

# ------------------------------------------------------------------------------
# Aerostructures Widget
# ------------------------------------------------------------------------------
class AerostructuresWidget(AnalysisDataWidget):
    title        = "Aerostructures"
    analysis_key = "aerostructures"

    # (display label, units, RCAIDE settings attribute)
    _SETTINGS_FIELDS = [
        ("Beam Elements per Wing", Units.Count,    "discretization"),
        ("Load Factor",            Units.Unitless, "load_factor"),
    ]

    # RCAIDE holds the coupling as 'coupled' or 'decoupled'; the form shows it as a checkbox
    _COUPLING_LABEL = "Coupled Aeroelastic Solution"

    def __init__(self):
        super().__init__()

        labels = [(label, units) for label, units, _ in self._SETTINGS_FIELDS]
        labels.append((self._COUPLING_LABEL, Units.Boolean))
        self.data_entry_widget = DataEntryWidget(labels, num_cols=1)
        self.main_layout.addWidget(self.data_entry_widget)
        self.main_layout.addWidget(create_line_bar())
        self.setLayout(self.main_layout)

        # start from the settings of the RCAIDE analysis
        self.load_analysis(RCAIDE.Framework.Analyses.Aerostructures.Finite_Element_Analysis())

    def create_analysis(self, vehicle: RCAIDE.Vehicle):
        aerostructures = RCAIDE.Framework.Analyses.Aerostructures.Finite_Element_Analysis()
        values = self.form_values()
        for label, units, attribute in self._SETTINGS_FIELDS:
            if values[label][0] is not None:
                aerostructures.settings[attribute] = values[label][0]
        self.write_coupling(aerostructures)
        return aerostructures

    def settings_fields(self):
        return self._SETTINGS_FIELDS

    def load_analysis(self, analysis):
        super().load_analysis(analysis)
        coupled = analysis.settings.aeroelastic_coupling == 'coupled'
        self.data_entry_widget.load_data({self._COUPLING_LABEL: [coupled, 0]})
        self.mark_loaded()

    def write_changes(self, analysis):
        super().write_changes(analysis)
        if self.form_values()[self._COUPLING_LABEL][0] != self.loaded_values[self._COUPLING_LABEL][0]:
            self.write_coupling(analysis)

    def write_coupling(self, analysis):
        if self.form_values()[self._COUPLING_LABEL][0]:
            analysis.settings.aeroelastic_coupling = 'coupled'
        else:
            analysis.settings.aeroelastic_coupling = 'decoupled'
