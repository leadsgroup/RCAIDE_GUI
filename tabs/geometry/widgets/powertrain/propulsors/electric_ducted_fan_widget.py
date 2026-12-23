# RCAIDE_GUI/tabs/geometry/widgets/powertrain/propulsors/electric_ducted_fan_widget.py

import RCAIDE

from tabs.geometry.widgets.powertrain.propulsors.base_propulsor_widget import (
    BasePropulsorWidget,
    DUCTED_FAN_FIELDS,
    INVERTER_FIELDS,
    MOTOR_FIELDS,
)


class ElectricDuctedFanWidget(BasePropulsorWidget):
    # Electric ducted fans combine motor, ducted fan, and inverter subcomponents.
    propulsor_type = "Electric Ducted Fan"
    propulsor_class = RCAIDE.Library.Components.Powertrain.Propulsors.Electric_Ducted_Fan
    subcomponent_classes = {
        "motor": RCAIDE.Library.Components.Powertrain.Converters.DC_Motor,
        "ducted_fan": RCAIDE.Library.Components.Powertrain.Converters.Ducted_Fan,
        "inverter": RCAIDE.Library.Components.Powertrain.Modulators.Inverter,
    }
    type_fields = MOTOR_FIELDS + DUCTED_FAN_FIELDS + INVERTER_FIELDS
