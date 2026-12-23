# tests/test_analyses.py
#
# Regression tests for RCAIDE_GUI: JSON loading and analysis runner pipeline.
# Runners are called directly after building state via rcaide_io; missions are built by the Mission tab (offscreen Qt).
#
# Run with:  pytest tests/test_analyses.py -v
#            pytest tests/test_analyses.py -v -k "cessna"  (single aircraft)
#
# Pattern mirrors RCAIDE VnV/test_digital_hangar.py and test_tutorials.py:
#   load JSON → populate rcaide_io globals → call runner → check result shape/type.

import os
import sys
import json
import time

import pytest
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Make sure RCAIDE_GUI root is on the path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtWidgets import QApplication
QT_APP = QApplication.instance() or QApplication(sys.argv)

import rcaide_io
import RCAIDE
from utilities import APP_DATA

AIRCRAFT_DIR = os.path.join(APP_DATA, 'aircraft')

# ---------------------------------------------------------------------------
# Helper: find all aircraft JSON files
# ---------------------------------------------------------------------------

def _aircraft_jsons():
    return sorted(
        f for f in os.listdir(AIRCRAFT_DIR)
        if f.endswith('.json')
    )


# ---------------------------------------------------------------------------
# Helper: load a JSON file into rcaide_io globals
# ---------------------------------------------------------------------------

def load_aircraft(filename):
    """Populate rcaide_io globals from an aircraft JSON file."""
    path = os.path.join(AIRCRAFT_DIR, filename)
    with open(path) as fh:
        data_str = fh.read()
    rcaide_io.read_from_json(data_str, source_dir=AIRCRAFT_DIR)


# ---------------------------------------------------------------------------
# Helper: build rcaide_mission with the GUI Mission tab (offscreen Qt)
# ---------------------------------------------------------------------------

def build_mission():
    """Build rcaide_io.rcaide_mission from rcaide_io.mission_data the way the GUI does, through the Mission tab."""
    from tabs.mission.mission import MissionWidget
    MissionWidget().load_from_values()
    return rcaide_io.rcaide_mission


# ---------------------------------------------------------------------------
# Helper: first config tag in rcaide_io.rcaide_analyses
# ---------------------------------------------------------------------------

def first_config_tag():
    analyses = getattr(rcaide_io, 'rcaide_analyses', None)
    if not analyses:
        pytest.skip('No analyses available — JSON may lack analysis_data.')
    return next(iter(analyses))


# ===========================================================================
# 1. JSON loading — parametrize over every aircraft file
# ===========================================================================

@pytest.mark.parametrize('filename', _aircraft_jsons())
def test_json_load(filename):
    """Every aircraft JSON must load without error and populate core state."""
    t0 = time.time()
    load_aircraft(filename)
    elapsed = time.time() - t0

    assert rcaide_io.vehicle is not None, 'vehicle not populated'
    assert rcaide_io.rcaide_configs is not None, 'configs not populated'
    assert len(rcaide_io.rcaide_configs) > 0, 'config list is empty'

    print(f'  {filename}: {len(rcaide_io.rcaide_configs)} configs, {elapsed:.2f}s')


# ===========================================================================
# 2. Stall speed — from the estimated maximum lift coefficient of a configuration
# ===========================================================================

def test_stall_speed_cessna_172():
    """Stall speed and maximum lift coefficient must be positive for the Cessna 172 cruise config."""
    from tabs.performance.analysis_registry import run_stall_speed, format_stall_speed
    load_aircraft('Cessna_172.json')
    result = run_stall_speed(
        {
            'Altitude (m)':  0.0,
            'Delta ISA (K)': 0.0,
            'Weight (kg)':   0.0,   # uses vehicle.mass_properties.takeoff
        },
        config_tag='cruise',
    )
    stall_speed = result.stall_speed[0, 0]
    assert stall_speed > 0, 'stall speed must be positive'
    assert result.maximum_lift_coefficient[0, 0] > 0, 'maximum lift coefficient must be positive'
    assert len(format_stall_speed(result)) == 3
    print(f'  Cessna 172 stall speed: {stall_speed:.2f} m/s, CLmax {result.maximum_lift_coefficient[0, 0]:.3f}')


# ===========================================================================
# 3. Take-off field length
# ===========================================================================

def test_tofl_atr72():
    """TOFL must return a positive length for the ATR-72 takeoff config."""
    from tabs.performance.analysis_registry import run_tofl, format_tofl
    load_aircraft('ATR_72.json')
    result = run_tofl(
        {
            'Altitude (m)':           0.0,
            'Delta ISA (K)':          0.0,
            'Takeoff Weight (kg)':    0.0,   # uses vehicle.mass_properties.takeoff
        },
        config_tag='takeoff',
    )
    tofl = result.field_length[0, 0]
    assert tofl > 0, 'TOFL must be positive'
    assert len(format_tofl(result)) == 2
    print(f'  ATR-72 TOFL: {tofl:.1f} m')


# ===========================================================================
# 4. Landing field length
# ===========================================================================

def test_lfl_atr72():
    """LFL must return a positive length for the ATR-72 landing config."""
    from tabs.performance.analysis_registry import run_lfl
    load_aircraft('ATR_72.json')
    result = run_lfl(
        {
            'Altitude (m)':        0.0,
            'Delta ISA (K)':       0.0,
            'Landing Weight (kg)': 0.0,   # uses vehicle.mass_properties.landing
        },
        config_tag='landing',
    )
    lfl = result.field_length[0, 0]
    assert lfl > 0, 'LFL must be positive'
    print(f'  ATR-72 LFL: {lfl:.1f} m')


# ===========================================================================
# 5. V-n diagram
# ===========================================================================

def test_vn_diagram_cessna_172():
    """V-n diagram must produce finite maneuvering speeds."""
    from tabs.performance.analysis_registry import run_vn_diagram
    load_aircraft('Cessna_172.json')
    result = run_vn_diagram(
        {'Altitude (m)': 0.0, 'Delta ISA (K)': 0.0},
        config_tag='cruise',
    )
    assert hasattr(result, 'Va'), 'result missing Va'
    assert result.Va.positive > 0, 'Va positive must be > 0'
    print(f'  Cessna 172 Va+: {result.Va.positive:.1f} KEAS, Vc: {result.Vc:.1f} KEAS')


# ===========================================================================
# 6. Aerodynamic polars
# ===========================================================================

def test_aero_polars_cessna_172():
    """Aero polars must return non-trivial CL and CD arrays."""
    from tabs.performance.analysis_registry import run_aero_polars
    load_aircraft('Cessna_172.json')
    result = run_aero_polars(
        {
            'AoA Min (deg)':    -5.0,
            'AoA Max (deg)':    10.0,
            'Number of Points':  8,
            'Mach Number':       0.18,
            'Altitude (m)':      0.0,
        },
        config_tag='cruise',
    )
    cl = np.asarray(result.aerodynamics.coefficients.lift.total).flatten()
    cd = np.asarray(result.aerodynamics.coefficients.drag.total).flatten()
    assert cl.shape[0] == 8, 'expected 8 CL points'
    assert cl.max() > 0, 'max CL must be positive'
    assert cd.min() > 0, 'CD must be positive'
    print(f'  Cessna 172 CLmax: {cl.max():.4f}, CDmin: {cd.min():.5f}')


# ===========================================================================
# 6b. Wing structural analysis
# ===========================================================================

AEROSTRUCTURES_PARAMETERS = {
    'Wing Tag':              'main_wing',
    'Angle of Attack (deg)': 2.0,
    'Mach Number':           0.78,
    'Altitude (m)':          10000.0,
}


def save_analyses_with_aerostructures(beam_elements):
    """Build rcaide_io.rcaide_analyses the way the Analyses tab does, with Aerostructures checked."""
    from PyQt6.QtCore import Qt
    from tabs.mission.widgets import MissionAnalysisWidget
    from tabs.analysis.widgets import AerostructuresWidget
    widget = MissionAnalysisWidget()
    for index, analysis_widget in enumerate(widget.widgets):
        if isinstance(analysis_widget, AerostructuresWidget):
            analysis_widget.data_entry_widget.data_fields['Beam Elements per Wing'][0].setText(str(beam_elements))
            widget.tree_widget.topLevelItem(index).setCheckState(1, Qt.CheckState.Checked)
    widget.save_analyses()


def test_wing_structure_boeing_737():
    """The Performance tab runner must return what RCAIDE returns for analyses built by hand."""
    from tabs.performance.analysis_registry import run_aerostructures, format_aerostructures
    from RCAIDE.Framework.Core import Units
    from RCAIDE.Library.Methods.Performance import compute_aircraft_aerostructural_polars
    load_aircraft('Boeing_737_800.json')
    save_analyses_with_aerostructures(beam_elements=100)

    gui_analyses = rcaide_io.rcaide_analyses['cruise']
    assert gui_analyses.aerostructures.settings.discretization == 100, 'beam elements did not reach RCAIDE'
    result = run_aerostructures(AEROSTRUCTURES_PARAMETERS, config_tag='cruise')

    # reference: the same aerodynamic settings, with the structural analysis set up directly in RCAIDE
    analyses         = RCAIDE.Framework.Analyses.Vehicle()
    analyses.vehicle = rcaide_io.rcaide_configs['cruise']
    analyses.append(RCAIDE.Framework.Analyses.Geometry.Geometry())
    aerodynamics          = RCAIDE.Framework.Analyses.Aerodynamics.Vortex_Lattice_Method()
    aerodynamics.settings = gui_analyses.aerodynamics.settings
    analyses.append(aerodynamics)
    aerostructures = RCAIDE.Framework.Analyses.Aerostructures.Finite_Element_Analysis()
    aerostructures.settings.discretization = 100
    analyses.append(aerostructures)
    analyses.append(RCAIDE.Framework.Analyses.Planets.Earth())
    analyses.append(RCAIDE.Framework.Analyses.Atmospheric.US_Standard_1976())
    alpha     = np.array([[2.0 * Units.degrees]])
    reference = compute_aircraft_aerostructural_polars(analyses=analyses, angle_of_attacks=alpha,
                                                 mach_numbers=np.ones_like(alpha) * 0.78, altitude=10000.0)

    assert result.deflection.shape == (1, 101, 3), 'one flight condition, 101 beam nodes'
    assert np.allclose(result.deflection, reference.main_wing.deflection, rtol=1e-10, atol=0.0)
    assert np.allclose(result.normal_stress, reference.main_wing.normal_stress, rtol=1e-10, atol=0.0)
    assert np.allclose(result.margin_of_safety, reference.main_wing.margin_of_safety, rtol=1e-10, atol=0.0)

    # a lifting wing bends up, and is far from yield in 1 g cruise
    assert result.deflection[0, -1, 2] > 0, 'tip must deflect upward'
    assert result.margin_of_safety.min() > 0, 'wing must not yield in cruise'
    rows = format_aerostructures(result)
    assert len(rows) == 6
    print(f'  737-800 tip deflection: {result.deflection[0, -1, 2]:.3f} m, min margin of safety: {result.margin_of_safety.min():.2f}')


def test_wing_structure_stiffer_skin_bends_less():
    """A thicker skin entered in the wing form, in millimeters, must reach the beam model and stiffen the wing."""
    from tabs.performance.analysis_registry import run_aerostructures
    from tabs.geometry.frames.wings.wings_frame import WingsFrame
    load_aircraft('Boeing_737_800.json')

    def wing_form_data():
        for slot in rcaide_io.rcaide_vehicle:
            if isinstance(slot, list) and slot and isinstance(slot[0], dict) and 'sections' in slot[0]:
                return [wing for wing in slot if wing['name'] == 'main_wing'][0]

    def tip_deflection():
        save_analyses_with_aerostructures(beam_elements=100)
        return run_aerostructures(AEROSTRUCTURES_PARAMETERS, config_tag='cruise').deflection[0, -1, 2]

    baseline = tip_deflection()

    # double both skins: 6.5 mm to 13 mm
    frame = WingsFrame()
    frame.load_data(wing_form_data(), 0)
    for label in ('Top Skin Thickness', 'Bottom Skin Thickness'):
        field, unit_picker = frame.structural_entry_widget.data_fields[label]
        unit_picker.set_index(2)
        field.setText('13.0')
    _, wing = frame.get_data_values()
    assert abs(wing.structural.top_skin.thickness - 0.013) < 1e-12, 'millimeters were not converted to meters'
    for config in rcaide_io.rcaide_configs:
        config.wings.main_wing.structural = wing.structural

    stiffer = tip_deflection()
    assert 0 < stiffer < baseline, 'thicker skins must reduce the tip deflection'
    print(f'  737-800 tip deflection: {baseline:.3f} m with 6.5 mm skins, {stiffer:.3f} m with 13 mm skins')


def test_wing_structure_json_round_trip():
    """Wing box structure edited in the form must survive a save to JSON and a reload."""
    from tabs.geometry.frames.wings.wings_frame import WingsFrame
    load_aircraft('Boeing_737_800.json')

    def wing_form_data():
        for slot in rcaide_io.rcaide_vehicle:
            if isinstance(slot, list) and slot and isinstance(slot[0], dict) and 'sections' in slot[0]:
                return [wing for wing in slot if wing['name'] == 'main_wing'][0]

    frame = WingsFrame()
    frame.load_data(wing_form_data(), 0)
    frame.material_combo.setCurrentText('Aluminum 2024 Alloy')
    frame.front_spar_type_combo.setCurrentText('I Beam')
    frame.structural_entry_widget.data_fields['Front Spar Cap Width'][0].setText('0.08')
    frame.structural_entry_widget.data_fields['Front Spar Cap Thickness'][0].setText('0.01')
    frame.wing_sections_layout.itemAt(0).widget().data_entry_widget.data_fields['Front Spar Percent Chord'][0].setText('0.15')
    _, wing = frame.get_data_values()
    rcaide_io.vehicle.wings['main_wing'] = wing

    vehicle_dict = rcaide_io.add_default_unit_arguments(rcaide_io.make_json_safe(rcaide_io._build_dict_base_with_types(rcaide_io.vehicle)))
    data_str     = json.dumps({'rcaide_vehicle': vehicle_dict, 'config_data': [], 'analysis_data': [], 'mission_data': []})
    rcaide_io.read_from_json(data_str, source_dir=AIRCRAFT_DIR)

    structural = rcaide_io.vehicle.wings.main_wing.structural
    assert type(structural.material) is RCAIDE.Library.Attributes.Materials.Aluminum_2024_Alloy
    assert structural.front_spar.type == 'I_Beam'
    assert structural.front_spar.cap_width == 0.08 and structural.front_spar.cap_thickness == 0.01
    assert list(rcaide_io.vehicle.wings.main_wing.segments.values())[0].structural.front_spar.percent_chord_location == 0.15

    # and the form shows the same values again
    form = wing_form_data()
    assert form['Structural Material'] == 'Aluminum 2024 Alloy' and form['Front Spar Type'] == 'I Beam'
    assert form['Front Spar Cap Width'][0] == 0.08
    assert form['sections'][0]['Front Spar Percent Chord'][0] == 0.15


def test_wing_structure_missing_aerostructures_raises():
    """run_aerostructures must raise a clear ValueError when the Aerostructures analysis is not enabled."""
    from tabs.performance.analysis_registry import run_aerostructures
    load_aircraft('Boeing_737_800.json')
    with pytest.raises(ValueError, match='Aerostructures'):
        run_aerostructures(AEROSTRUCTURES_PARAMETERS, config_tag='cruise')


def test_wing_structure_vertical_wing_raises():
    """The beam model does not apply to a vertical wing, and the runner must say so."""
    from tabs.performance.analysis_registry import run_aerostructures
    load_aircraft('Boeing_737_800.json')
    save_analyses_with_aerostructures(beam_elements=100)
    parameters = dict(AEROSTRUCTURES_PARAMETERS)
    parameters['Wing Tag'] = 'vertical_stabilizer'
    with pytest.raises(ValueError, match='vertical'):
        run_aerostructures(parameters, config_tag='cruise')


# ===========================================================================
# 6c. Analyses tab: show the loaded analyses, and save only what was changed
# ===========================================================================

def analyses_tab():
    """The Analyses tab showing the analyses of the loaded aircraft."""
    from tabs.analysis.analysis import AnalysisWidget
    tab = AnalysisWidget()
    tab.load_from_values()
    return tab


def analysis_row(form, title):
    """The tree row and the panel of one analysis in the Analyses tab."""
    for index in range(form.tree_widget.topLevelItemCount()):
        if form.tree_widget.topLevelItem(index).text(0) == title:
            return form.tree_widget.topLevelItem(index), form.widgets[index]


def saved_analyses_by_type(analysis_data):
    """Saved analyses of each configuration by class name, without the empty slots."""
    saved = {}
    for entry in analysis_data:
        saved[entry['tag']] = {}
        for sub_analysis in entry['sub_analyses']:
            if sub_analysis['__type__'] != 'builtins.NoneType':
                saved[entry['tag']][sub_analysis['__type__']] = sub_analysis
    return saved


@pytest.mark.parametrize('filename', _aircraft_jsons())
def test_analyses_tab_save_without_edits(filename):
    """Opening the Analyses tab and saving without an edit must leave every configuration's analyses as in the file."""
    with open(os.path.join(AIRCRAFT_DIR, filename)) as fh:
        in_file = json.load(fh)['analysis_data']
    load_aircraft(filename)
    tab  = analyses_tab()
    form = tab.analysis_content
    form.save_analyses()

    before = saved_analyses_by_type(in_file)
    after  = saved_analyses_by_type(json.loads(json.dumps(rcaide_io.analysis_data)))
    for tag, analyses in before.items():
        if analyses:
            assert after[tag] == analyses, f'{filename}: analyses of {tag} changed'

    # and the aircraft can still be written to a file
    assert json.loads(rcaide_io.write_to_json())['analysis_data']


def test_analyses_tab_shows_loaded_analyses():
    """The tab must show which analyses the aircraft has and the settings it was saved with."""
    from PyQt6.QtCore import Qt
    load_aircraft('Tiltrotor.json')
    tab      = analyses_tab()
    form     = tab.analysis_content
    analyses = list(rcaide_io.rcaide_analyses.values())[0]

    row, panel = analysis_row(form, 'Stability')
    assert (row.checkState(1) == Qt.CheckState.Checked) == (analyses.stability is not None)
    row, panel = analysis_row(form, 'Aerostructures')
    assert row.checkState(1) == Qt.CheckState.Unchecked

    row, panel = analysis_row(form, 'Aerodynamics')
    shown      = panel.form_values()
    assert shown['Spanwise Vortices'][0] == analyses.aerodynamics.settings.number_of_spanwise_vortices
    assert shown['Chordwise Vortices'][0] == analyses.aerodynamics.settings.number_of_chordwise_vortices

    row, panel = analysis_row(form, 'Weights')
    assert panel._CLASS_MAP[panel.weight_selection.currentText()] is type(analyses.weights)


def test_analyses_tab_edit_changes_only_that_setting():
    """One edited setting must reach every configuration, and nothing else may change."""
    load_aircraft('Tiltrotor.json')
    tab        = analyses_tab()
    form       = tab.analysis_content
    row, panel = analysis_row(form, 'Aerodynamics')
    form.save_analyses()
    before     = saved_analyses_by_type(json.loads(json.dumps(rcaide_io.analysis_data)))

    panel.data_entry_widget.data_fields['Fuselage Lift Correction'][0].setText('1.3')
    form.save_analyses()
    after = saved_analyses_by_type(json.loads(json.dumps(rcaide_io.analysis_data)))

    aerodynamics = 'RCAIDE.Framework.Analyses.Aerodynamics.Vortex_Lattice_Method.Vortex_Lattice_Method'
    for tag, analyses in rcaide_io.rcaide_analyses.items():
        assert analyses.aerodynamics.settings.fuselage_lift_correction == 1.3, tag
        assert analyses.vehicle is rcaide_io.rcaide_configs[tag]

        # the saved analyses differ from before only by that one setting
        assert after[tag][aerodynamics]['diff']['settings'].pop('fuselage_lift_correction') == [1.3, 0]
        if not after[tag][aerodynamics]['diff']['settings']:
            after[tag][aerodynamics]['diff'].pop('settings')
        if not after[tag][aerodynamics]['diff']:
            after[tag][aerodynamics].pop('diff')
        assert after[tag] == before[tag], tag

    # the Tiltrotor configurations do not share one set of aerodynamic settings, and still must not
    distinct = {json.dumps(after[tag][aerodynamics], sort_keys=True) for tag in after}
    assert len(distinct) > 1


def test_analyses_tab_enable_disable_and_change_class():
    """Enabling, disabling and choosing another analysis class must apply to every configuration."""
    from PyQt6.QtCore import Qt
    load_aircraft('Boeing_787.json')
    tab  = analyses_tab()
    form = tab.analysis_content

    aerostructures_row, aerostructures_panel = analysis_row(form, 'Aerostructures')
    stability_row, stability_panel           = analysis_row(form, 'Stability')
    weights_row, weights_panel               = analysis_row(form, 'Weights')
    assert stability_row.checkState(1) == Qt.CheckState.Checked

    aerostructures_row.setCheckState(1, Qt.CheckState.Checked)
    aerostructures_panel.data_entry_widget.data_fields['Coupled Aeroelastic Solution'].setChecked(True)
    stability_row.setCheckState(1, Qt.CheckState.Unchecked)
    weights_panel.weight_selection.setCurrentText('Cryogenic Transport')
    form.save_analyses()

    for tag, analyses in rcaide_io.rcaide_analyses.items():
        assert type(analyses.aerostructures) is RCAIDE.Framework.Analyses.Aerostructures.Finite_Element_Analysis, tag
        assert analyses.aerostructures.settings.aeroelastic_coupling == 'coupled'
        assert analyses.stability is None, tag
        assert type(analyses.weights) is RCAIDE.Framework.Analyses.Weights.Cryogenic_Transport, tag

    # a second save with one more edit works on top of the first
    aerostructures_panel.data_entry_widget.data_fields['Beam Elements per Wing'][0].setText('120')
    form.save_analyses()
    for tag, analyses in rcaide_io.rcaide_analyses.items():
        assert analyses.aerostructures.settings.discretization == 120
        assert analyses.aerostructures.settings.aeroelastic_coupling == 'coupled'

    # and reloads from its saved form
    data_str = rcaide_io.write_to_json()
    rcaide_io.read_from_json(data_str, source_dir=AIRCRAFT_DIR)
    tab      = analyses_tab()
    form     = tab.analysis_content
    aerostructures_row, aerostructures_panel = analysis_row(form, 'Aerostructures')
    assert aerostructures_row.checkState(1) == Qt.CheckState.Checked
    assert aerostructures_panel.form_values()['Beam Elements per Wing'][0] == 120
    assert aerostructures_panel.form_values()['Coupled Aeroelastic Solution'][0]
    assert analysis_row(form, 'Stability')[0].checkState(1) == Qt.CheckState.Unchecked


# ===========================================================================
# 7. Payload-range diagram  [SLOW — full mission evaluated multiple times]
# ===========================================================================

@pytest.mark.slow
def test_payload_range_atr72():
    """Payload-range must return non-empty range and payload arrays."""
    from tabs.performance.analysis_registry import run_payload_range
    load_aircraft('ATR_72.json')
    build_mission()
    result = run_payload_range(
        {'Cruise Segment Tag': 'cruise', 'Fuel Reserve (%)': 5.0},
        config_tag='cruise',
    )
    r = np.asarray(result.range).flatten()
    p = np.asarray(result.payload).flatten()
    assert len(r) >= 2, 'range array too short'
    assert r[-1] > 0, 'ferry range must be positive'
    assert p[0] >= p[-1], 'payload should decrease from max-payload to ferry point'
    from RCAIDE.Framework.Core import Units
    print(f'  ATR-72 ferry range: {r[-1]/Units.nmi:.0f} nmi')


# ===========================================================================
# 8. Load & Trim diagram  [SLOW — full mission evaluated many times]
# ===========================================================================

@pytest.mark.slow
def test_load_trim_cessna_172():
    """Load & Trim must return MTOW and a loading envelope."""
    from tabs.performance.analysis_registry import run_load_trim
    load_aircraft('Cessna_172.json')
    build_mission()
    result = run_load_trim(
        {'Cruise Segment Tag': 'cruise', 'Discretization': 2},
        config_tag='cruise',
    )
    assert hasattr(result, 'MTOW'), 'result missing MTOW'
    assert result.MTOW > 0, 'MTOW must be positive'
    assert hasattr(result, 'loading_results'), 'result missing loading_results'
    print(f'  Cessna 172 MTOW: {result.MTOW:.0f} kg')


def test_load_trim_missing_stability_raises():
    """run_load_trim must raise a clear ValueError when stability is absent."""
    from tabs.performance.analysis_registry import run_load_trim
    from RCAIDE.Framework.Mission.Segments.Cruise.Constant_Speed_Constant_Altitude import (
        Constant_Speed_Constant_Altitude,
    )

    # Build a minimal mission with a cruise segment that has NO stability analysis
    seg = Constant_Speed_Constant_Altitude()
    seg.tag = 'cruise'
    seg.air_speed = 50.0
    seg.altitude  = 1000.0
    seg.distance  = 10000.0

    mission = RCAIDE.Framework.Mission.Sequential_Segments()
    mission.append_segment(seg)   # analyses deliberately empty — no stability
    rcaide_io.rcaide_mission = mission

    with pytest.raises(ValueError, match='Stability'):
        run_load_trim(
            {'Cruise Segment Tag': 'cruise', 'Discretization': 2},
            config_tag='cruise',
        )


# ===========================================================================
# 9. Nominal mission (mission.evaluate())  [SLOW — full mission evaluation]
# ===========================================================================

@pytest.mark.slow
def test_nominal_mission_cessna_172():
    """Full mission simulation must complete and return results for every segment."""
    load_aircraft('Cessna_172.json')
    mission = build_mission()
    assert len(mission.segments) > 0, 'mission has no segments'

    t0 = time.time()
    results = mission.evaluate()
    elapsed = time.time() - t0

    seg_results = list(results.segments.values())
    assert len(seg_results) > 0, 'no segment results returned'

    first_seg = seg_results[0]
    assert hasattr(first_seg.conditions, 'aerodynamics'), 'missing aerodynamics in results'
    print(f'  Cessna 172 mission: {len(seg_results)} segment(s), {elapsed:.1f}s')


# ===========================================================================
# 10. Multi-aircraft nominal missions — parametrized over available aircraft
# ===========================================================================

def _aircraft_with_missions():
    """Return filenames that have at least one mission segment."""
    candidates = []
    for filename in _aircraft_jsons():
        path = os.path.join(AIRCRAFT_DIR, filename)
        try:
            with open(path) as fh:
                d = json.load(fh)
            md = d.get('mission_data', [])
            has_segs = any(
                isinstance(entry, dict) and entry.get('segments')
                for entry in md
            )
            if has_segs:
                candidates.append(filename)
        except Exception:
            pass
    return candidates


@pytest.mark.slow
@pytest.mark.parametrize('filename', _aircraft_with_missions())
def test_nominal_mission(filename):
    """Every aircraft with a defined mission must simulate without crashing."""
    t0 = time.time()
    load_aircraft(filename)
    mission = build_mission()

    if len(mission.segments) == 0:
        pytest.skip(f'{filename}: mission_data present but no segments built')

    results = mission.evaluate()
    elapsed = time.time() - t0

    seg_results = list(results.segments.values())
    assert len(seg_results) > 0
    print(f'  {filename}: {len(seg_results)} segment(s), {elapsed:.1f}s')
