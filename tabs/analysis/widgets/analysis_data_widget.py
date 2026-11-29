# RCAIDE_GUI/tabs/analysis/widgets/analysis_data_widget.py

# Created: May 2023, M. Clarke
# ------------------------------------------------------------------------------
# Imports
# ------------------------------------------------------------------------------
import RCAIDE
from PyQt6.QtWidgets import QWidget, QLabel, QVBoxLayout, QComboBox
from utilities import create_line_bar, get_path_value, set_data

# ------------------------------------------------------------------------------
# Analysis Data Widget  (base)
# ------------------------------------------------------------------------------
class AnalysisDataWidget(QWidget):
    """
    Base class for all analysis panel widgets.

    Subclasses set `title` and `analysis_key` as class attributes; the header label and first
    divider are rendered automatically by this __init__.  Subclasses add their
    own content to self.main_layout and call self.setLayout(self.main_layout).

    A panel with settings holds them in self.data_entry_widget and lists them in settings_fields().
    A panel that chooses between RCAIDE analysis classes reports the choice in selection().
    """
    title = ""

    # name of this analysis in the RCAIDE vehicle analyses, e.g. 'aerodynamics'
    analysis_key = ""

    def __init__(self):
        super().__init__()
        self.main_layout = QVBoxLayout()
        if self.title:
            self.main_layout.addWidget(QLabel(f"<b>{self.title}</b>"))
            self.main_layout.addWidget(create_line_bar())

        # the form as it was when an analysis was last loaded or saved
        self.loaded_values    = {}
        self.loaded_selection = None

    def create_analysis(self, vehicle: RCAIDE.Vehicle):
        """Build a new RCAIDE analysis from the form."""
        return RCAIDE.Framework.Analyses.Analysis()

    def settings_fields(self):
        """Settings shown in the form now, as (display label, units, RCAIDE settings attribute)."""
        return []

    def selection(self):
        """Return the selected option's index or text, or None for panels without a selector."""
        return None

    def select_analysis(self, analysis):
        """Set the choice of analysis class to that of a loaded RCAIDE analysis."""
        pass

    def form_values(self):
        """Values of the settings in the form, in SI units."""
        if not self.settings_fields():
            return {}
        return self.data_entry_widget.get_values_si()

    def mark_loaded(self):
        """Remember the form as it is now, so a later save writes only what the user changed."""
        self.loaded_values    = self.form_values()
        self.loaded_selection = self.selection()

    def load_analysis(self, analysis):
        """Show a loaded RCAIDE analysis in the form."""
        self.select_analysis(analysis)
        values = {}
        for label, units, attribute in self.settings_fields():
            value = get_path_value(analysis.settings, attribute)
            if value is not None:
                values[label] = [value, 0]
        if values:
            self.data_entry_widget.load_data(values)
        self.mark_loaded()

    def write_changes(self, analysis):
        """Write to a loaded RCAIDE analysis the settings the user changed since it was loaded."""
        values = self.form_values()
        for label, units, attribute in self.settings_fields():
            if values[label][0] != self.loaded_values[label][0]:
                set_data(analysis.settings, attribute, values[label][0])


# ------------------------------------------------------------------------------
# Combo Box Analysis Widget  (intermediate base)
# ------------------------------------------------------------------------------
class ComboBoxAnalysisWidget(AnalysisDataWidget):
    """
    Base for analysis widgets whose only input is a combo-box selector.

    Subclasses define `title`, `analysis_key` and `options` as class attributes and implement
    `create_analysis` and `select_analysis`.
    """
    options = []

    def __init__(self):
        super().__init__()
        self.analysis_selector = QComboBox()
        self.analysis_selector.addItems(self.options)
        self.main_layout.addWidget(self.analysis_selector)
        self.main_layout.addWidget(create_line_bar())
        self.setLayout(self.main_layout)

    def selection(self):
        return self.analysis_selector.currentIndex()
