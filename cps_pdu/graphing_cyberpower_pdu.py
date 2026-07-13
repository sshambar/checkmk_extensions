#!/usr/bin/env python3
#
# Copyright (C) Scott Shambarger
# SPDX-License-Identifier: GPL-2.0-or-later
#
"""
  Metric and Perfometer definitions for phase and outputs, and inputs
"""

from cmk.graphing.v1 import Title
from cmk.graphing.v1.metrics import (Color, DecimalNotation, Metric, Sum,
                                     Unit, StrictPrecision, CriticalOf,
                                     WarningOf)
from cmk.graphing.v1.perfometers import (Closed, FocusRange, Open, Perfometer)
from cmk.graphing.v1.graphs import Graph, MinimalRange

metric_cyberpower_pdu_phase_power = Metric(
    name = "cps_pdu_phase_power",
    title = Title("Phase Power"),
    unit = Unit(DecimalNotation("W"), StrictPrecision(0)),
    color = Color.BLUE,
)

graph_cyberpower_pdu_phase_power = Graph(
    name = "cps_pdu_phase_power",
    title = Title("Phase Power"),
    minimal_range = MinimalRange(0, CriticalOf("cps_pdu_phase_power")),
    compound_lines = [
        Sum(title = Title("Phase Power"),
            color = Color.BLUE,
            summands = [ "cps_pdu_phase_power" ]),
    ],
    simple_lines = [
        Sum(title = Title("Near-Over"),
            color = Color.YELLOW,
            summands = [ WarningOf("cps_pdu_phase_power") ]),
        Sum(title = Title("Over"),
            color = Color.RED,
            summands = [ CriticalOf("cps_pdu_phase_power") ]),
    ],
)

metric_cyberpower_pdu_phase_amps = Metric(
    name = "cps_pdu_phase_amps",
    title = Title("Phase Current"),
    unit = Unit(DecimalNotation("A")),
    color = Color.BLUE,
)

graph_cyberpower_pdu_phase_amps = Graph(
    name = "cps_pdu_phase_amps",
    title = Title("Phase Current"),
    minimal_range = MinimalRange(0, CriticalOf("cps_pdu_phase_amps")),
    compound_lines = [
        Sum(title = Title("Phase Current"),
            color = Color.BLUE,
            summands = [ "cps_pdu_phase_amps" ]),
    ],
    simple_lines = [
        Sum(title = Title("Near-Over"),
            color = Color.YELLOW,
            summands = [ WarningOf("cps_pdu_phase_amps") ]),
        Sum(title = Title("Over"),
            color = Color.RED,
            summands = [ CriticalOf("cps_pdu_phase_amps") ]),
    ],
)

perfometer_cyberpower_pdu_phase_power = Perfometer(
    name = "cps_pdu_phase_power",
    focus_range = FocusRange(Closed(0),
                             Open(CriticalOf("cps_pdu_phase_power"))),
    segments = [ "cps_pdu_phase_power" ],
)

metric_cyberpower_pdu_outlet_power = Metric(
    name = "cps_pdu_outlet_power",
    title = Title("Outlet Power"),
    unit = Unit(DecimalNotation("W"), StrictPrecision(0)),
    color = Color.BLUE,
)

graph_cyberpower_pdu_outlet_power = Graph(
    name = "cps_pdu_outlet_power",
    title = Title("Outlet Power"),
    minimal_range = MinimalRange(0, CriticalOf("cps_pdu_outlet_power")),
    compound_lines = [
        Sum(title = Title("Outlet Power"),
            color = Color.BLUE,
            summands = [ "cps_pdu_outlet_power" ]),
    ],
    simple_lines = [
        Sum(title = Title("Near-Over"),
            color = Color.YELLOW,
            summands = [ WarningOf("cps_pdu_outlet_power") ]),
        Sum(title = Title("Over"),
            color = Color.RED,
            summands = [ CriticalOf("cps_pdu_outlet_power") ]),
    ],
)

metric_cyberpower_pdu_outlet_amps = Metric(
    name = "cps_pdu_outlet_amps",
    title = Title("Outlet Current"),
    unit = Unit(DecimalNotation("A")),
    color = Color.BLUE,
)

graph_cyberpower_pdu_outlet_amps = Graph(
    name = "cps_pdu_outlet_amps",
    title = Title("Outlet Current"),
    minimal_range = MinimalRange(0, CriticalOf("cps_pdu_outlet_amps")),
    compound_lines = [
        Sum(title = Title("Outlet Current"),
            color = Color.BLUE,
            summands = [ "cps_pdu_outlet_amps" ]),
    ],
    simple_lines = [
        Sum(title = Title("Near-Over"),
            color = Color.YELLOW,
            summands = [ WarningOf("cps_pdu_outlet_amps") ]),
        Sum(title = Title("Over"),
            color = Color.RED,
            summands = [ CriticalOf("cps_pdu_outlet_amps") ]),
    ],
)

perfometer_cyberpower_pdu_outlet_power = Perfometer(
    name = "cps_pdu_outlet_power",
    focus_range = FocusRange(Closed(0),
                             Open(CriticalOf("cps_pdu_outlet_power"))),
    segments = [ "cps_pdu_outlet_power" ],
)

metric_cyberpower_pdu_input_voltage = Metric(
    name = "cps_pdu_input_voltage",
    title = Title("Input Voltage"),
    unit = Unit(DecimalNotation("V")),
    color = Color.GREEN,
)

graph_cyberpower_pdu_input_voltage = Graph(
    name = "cps_pdu_input_voltage",
    title = Title("Input Voltage"),
    minimal_range = MinimalRange(WarningOf("cps_pdu_input_voltage"),
                                 CriticalOf("cps_pdu_input_voltage")),
    compound_lines = [
        Sum(title = Title("Input Voltage"),
            color = Color.GREEN,
            summands = [ "cps_pdu_input_voltage" ]),
    ],
    simple_lines = [
        Sum(title = Title("Min Voltage"),
            color = Color.BLUE,
            summands = [ WarningOf("cps_pdu_input_voltage") ]),
        Sum(title = Title("Max Voltage"),
            color = Color.RED,
            summands = [ CriticalOf("cps_pdu_input_voltage") ]),
    ],
)

metric_cyberpower_pdu_input_frequency = Metric(
    name = "cps_pdu_input_frequency",
    title = Title("Input Frequency"),
    unit = Unit(DecimalNotation("Hz")),
    color = Color.GREEN,
)

graph_cyberpower_pdu_input_frequency = Graph(
    name = "cps_pdu_input_frequency",
    title = Title("Input Frequency"),
    minimal_range = MinimalRange(WarningOf("cps_pdu_input_frequency"),
                                 CriticalOf("cps_pdu_input_frequency")),
    compound_lines = [
        Sum(title = Title("Input Frequency"),
            color = Color.GREEN,
            summands = [ "cps_pdu_input_frequency" ]),
    ],
    simple_lines = [
        Sum(title = Title("Min Frequency"),
            color = Color.BLUE,
            summands = [ WarningOf("cps_pdu_input_frequency") ]),
        Sum(title = Title("Max Frequency"),
            color = Color.RED,
            summands = [ CriticalOf("cps_pdu_input_frequency") ]),
    ],
)

metric_cyberpower_pdu_environ_temp = Metric(
    name = "cps_pdu_environ_temp",
    title = Title("Temperature"),
    unit = Unit(DecimalNotation("C")),
    color = Color.GREEN,
)

graph_cyberpower_pdu_environ_temp = Graph(
    name = "cps_pdu_environ_temp",
    title = Title("Temperature"),
    minimal_range = MinimalRange(WarningOf("cps_pdu_environ_temp"),
                                 CriticalOf("cps_pdu_environ_temp")),
    compound_lines = [
        Sum(title = Title("Temperature"),
            color = Color.GREEN,
            summands = [ "cps_pdu_environ_temp" ]),
    ],
    simple_lines = [
        Sum(title = Title("Min Temperature"),
            color = Color.BLUE,
            summands = [ WarningOf("cps_pdu_environ_temp") ]),
        Sum(title = Title("Max Temperature"),
            color = Color.RED,
            summands = [ CriticalOf("cps_pdu_environ_temp") ]),
    ],
)

metric_cyberpower_pdu_environ_humidity = Metric(
    name = "cps_pdu_environ_humidity",
    title = Title("Humidity"),
    unit = Unit(DecimalNotation("% RH")),
    color = Color.GREEN,
)

graph_cyberpower_pdu_environ_humidity = Graph(
    name = "cps_pdu_environ_humidity",
    title = Title("Humidity"),
    minimal_range = MinimalRange(WarningOf("cps_pdu_environ_humidity"),
                                 CriticalOf("cps_pdu_environ_humidity")),
    compound_lines = [
        Sum(title = Title("Humidity"),
            color = Color.GREEN,
            summands = [ "cps_pdu_environ_humidity" ]),
    ],
    simple_lines = [
        Sum(title = Title("Min Humidity"),
            color = Color.BLUE,
            summands = [ WarningOf("cps_pdu_environ_humidity") ]),
        Sum(title = Title("Max Humidity"),
            color = Color.RED,
            summands = [ CriticalOf("cps_pdu_environ_humidity") ]),
    ],
)

perfometer_cyberpower_environ_temp = Perfometer(
    name="cps_pdu_environ_temp",
    focus_range = FocusRange(Open(WarningOf('cps_pdu_environ_temp')),
                             Open(CriticalOf('cps_pdu_environ_temp'))),
    segments = [ "cps_pdu_environ_temp" ],
)
