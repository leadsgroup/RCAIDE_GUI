# RCAIDE_GUI/tabs/mission/widgets/mission_analysis_widget.py

# Created: May 2023, M. Clarke
# ------------------------------------------------------------------------------
# Imports
# ------------------------------------------------------------------------------
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QTreeWidget, \
    QTreeWidgetItem, QHeaderView, QPushButton, QLabel

from tabs.analysis.widgets import *
from tabs import TabWidget
from utilities import create_scroll_area
import rcaide_io
import RCAIDE
from RCAIDE.Input_Output.export_data import _build_analysis_data as build_analysis_data

# ============================================================
#  Full Functional Analysis Widget (used by Mission tab)
# ============================================================
class MissionAnalysisWidget(TabWidget):
    def __init__(self):
        super(MissionAnalysisWidget, self).__init__()

        options = [
            "Aerodynamics",
            "Atmospheric",
            "Planets",
            "Weights",
            "Geometry",
            "Energy",
            "Propulsion",
            "Costs",
            "Aeroacoustics",
            "Stability",
            "Aerostructures",
        ]

        self.tree_frame_layout = QVBoxLayout()
        self.tree_widget = QTreeWidget()

        save_analysis_button = QPushButton("Save Analyses")
        save_analysis_button.clicked.connect(self.save_analyses)

        self.tree_frame_layout.addWidget(save_analysis_button)
        self.tree_frame_layout.addWidget(self.tree_widget)

        self.tree_widget.setColumnCount(2)
        self.tree_widget.setHeaderLabels(["Analysis", "Enabled"])
        header = self.tree_widget.header()
        assert header is not None
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)

        for index, option in enumerate(options):
            item = QTreeWidgetItem([option])
            if index > 5:
                item.setCheckState(1, Qt.CheckState.Unchecked)
            else:
                item.setData(1, Qt.ItemDataRole.CheckStateRole, Qt.CheckState.Checked)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsUserCheckable & ~Qt.ItemFlag.ItemIsEnabled)

            self.tree_widget.addTopLevelItem(item)

        self.tree_widget.itemChanged.connect(self.handleItemChanged)

        self.base_layout = QHBoxLayout()
        self.base_layout.addLayout(self.tree_frame_layout, 1)

        self.main_layout = None
        layout_scroll = create_scroll_area(self, False)
        self.base_layout.addLayout(layout_scroll, 4)

        assert self.main_layout is not None and isinstance(self.main_layout, QVBoxLayout)

        self.analysis_widgets = [
            AerodynamicsWidget,
            AtmosphereWidget,
            PlanetsWidget,
            WeightsWidget,
            GeometryWidget,
            EnergyWidget,
            PropulsionWidget,
            CostsWidget,
            AeroacousticsWidget,
            StabilityWidget,
            AerostructuresWidget,
        ]
        self.widgets = []

        for index, analysis_widget in enumerate(self.analysis_widgets):
            widget = analysis_widget()
            assert isinstance(widget, AnalysisDataWidget)
            if index >= 5:
                widget.setVisible(False)
            else:
                widget.setVisible(True)

            self.widgets.append(widget)
            self.main_layout.addWidget(widget)

        self.main_layout.addStretch()
        self.main_layout.setSpacing(3)
        self.base_layout.setSpacing(3)
        self.setLayout(self.base_layout)

        self.mark_loaded()

    # ============================================================
    #  Logic for enabling/disabling sub-analyses
    # ============================================================
    def handleItemChanged(self, item, column):
        if column != 1:
            return

        index = self.tree_widget.indexOfTopLevelItem(item)
        layout_item = self.main_layout.itemAt(index)
        assert layout_item is not None
        widget = layout_item.widget()
        assert widget is not None
        widget.setVisible(item.checkState(1) == Qt.CheckState.Checked)

    def load_from_values(self):
        """Show the analyses of the loaded aircraft: which are enabled, and their settings.

        The form holds one set of settings, so it shows those of the first configuration. Saving writes only
        what the user changed in the form, so the other configurations keep their own settings.
        """
        if not rcaide_io.rcaide_analyses:
            return

        analyses = list(rcaide_io.rcaide_analyses.values())[0]
        for index, widget in enumerate(self.widgets):
            analysis = None
            if widget.analysis_key in analyses:
                analysis = analyses[widget.analysis_key]
            if analysis is not None:
                widget.load_analysis(analysis)

            # the first six analyses are always enabled; the others follow the loaded aircraft
            item = self.tree_widget.topLevelItem(index)
            if item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
                if analysis is not None:
                    item.setCheckState(1, Qt.CheckState.Checked)
                else:
                    item.setCheckState(1, Qt.CheckState.Unchecked)

        self.mark_loaded()

    def mark_loaded(self):
        """Remember which analyses are enabled and their settings, as the state the next save compares against."""
        self.loaded_check_states = []
        for index, widget in enumerate(self.widgets):
            self.loaded_check_states.append(self.get_check_state(index))
            widget.mark_loaded()

    def get_check_state(self, index) -> bool:
        top_level_item = self.tree_widget.topLevelItem(index)
        assert top_level_item is not None
        return top_level_item.checkState(1) == Qt.CheckState.Checked

    def save_analyses(self):
        if (not getattr(rcaide_io, "config_data", None) and
                not getattr(rcaide_io, "rcaide_configs", None)):
            raise RuntimeError(
                "No aircraft configuration data found. "
                "Create a configuration in the Aircraft Configs tab."
            )
        if (not getattr(rcaide_io, "rcaide_configs", None) or
                not rcaide_io.rcaide_configs):
            from tabs.configurations.configurations import build_rcaide_configs_from_geometry
            try:
                rcaide_io.rcaide_configs = build_rcaide_configs_from_geometry()
            except Exception as exc:
                raise RuntimeError(
                    "No RCAIDE configurations found. "
                    "Save a configuration in the Aircraft Configs tab."
                ) from exc

        loaded_analyses = rcaide_io.rcaide_analyses
        saved_analyses  = {}
        form_keys       = [widget.analysis_key for widget in self.widgets]

        # Build one RCAIDE analysis container per aircraft configuration.
        for tag, config in rcaide_io.rcaide_configs.items():

            analyses = RCAIDE.Framework.Analyses.Vehicle()
            analyses.vehicle = config

            # analyses of this configuration before the save, if it had any
            loaded = None
            if loaded_analyses and tag in loaded_analyses:
                loaded = loaded_analyses[tag]

            # analyses the form has no panel for (emissions) are kept as loaded
            if loaded is not None:
                for key in list(analyses.keys()):
                    if key != 'vehicle' and key not in form_keys and loaded[key] is not None:
                        loaded[key].vehicle = config
                        analyses[key] = loaded[key]

            for index, widget in enumerate(self.widgets):
                assert isinstance(widget, AnalysisDataWidget)
                enabled         = self.get_check_state(index)
                enabled_changed = enabled != self.loaded_check_states[index]

                existing = None
                if loaded is not None and widget.analysis_key in loaded:
                    existing = loaded[widget.analysis_key]

                if existing is None:
                    # On the first save for this configuration, include each enabled analysis.
                    # On later saves, add a missing analysis only if the user just enabled it.
                    if enabled and (loaded is None or enabled_changed):
                        analysis = widget.create_analysis(config)
                        if analysis is not None:
                            analyses.append(analysis)
                elif enabled_changed and not enabled:
                    # the user disabled this analysis
                    pass
                elif widget.selection() != widget.loaded_selection:
                    # the user chose another analysis class
                    analyses.append(widget.create_analysis(config))
                else:
                    # keep the loaded analysis, with the settings the user changed
                    widget.write_changes(existing)
                    existing.vehicle = config
                    analyses[widget.analysis_key] = existing

            saved_analyses[tag] = analyses

        rcaide_io.rcaide_analyses = saved_analyses
        rcaide_io.analysis_data   = build_analysis_data(saved_analyses)
        self.mark_loaded()
