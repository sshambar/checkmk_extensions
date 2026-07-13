#!/usr/bin/env python3
#
# Copyright (C) Scott Shambarger
# SPDX-License-Identifier: GPL-2.0-or-later
#
# cyberpower_pdu_status.py v0.9.6
#
"""
  amps|volts|hz = float
  watts = int
  alarm = None|"low"|"near-over"|"over"
  fault = None|"over"|"under"
  input = "A"|"B"|"none"

  ATS/PDU parse functions generate the following object:

  'devices': { '<mod>':
    { 'name': str, 'model': str, 'serial': str, 'fw': str
      (*rmcard* 'agent': str, 'aserial', str 'afw': str ) }
  'phases': { '[<mod>-]<num>':
    { 'alarm': alarm, 'amps': amps, 'power': watts, 'module': '<mod>',
      'low': amps, 'near-over': amps, 'over': amps, 'unit': 'A' } }
  'outlets': { '[<mod>-]<num>':
    { 'name': str, 'state': 'on'|'off', 'alarm': alarm, 'module': '<mod>',
      (*metered* 'amps': amps, 'power': watts, 'low': watts,
       'near-over': watts, 'over': watts, 'unit': 'W' ) } }
  'sources': { '<mod>':
    { 'redundant': 'lost'|'full', 'sync': 'in'|'out', 'input': input,
      'voltage': volts, 'vrange': volts, 'frange': hz, 'nfreq': hz} }
  'inputs': { '<mod>-A' | '<mod>-B':
    { 'name': str, 'voltage': volts, 'voltageFault': fault,
      'freq': hz, 'freqFault': fault } }

  Environ parse functions generate the following object:
  'environs': { '0':
    { 'name': location-or-name, 'temp': temp, 'hiTemp': temp, 'loTemp': temp,
      'hum': percent, 'hiHum': percent, 'loHum': percent }
"""

from collections.abc import Mapping, Sequence
from typing import Any, Union
from pprint import pprint

from cmk.agent_based.v2 import (
    CheckPlugin,
    CheckResult,
    DiscoveryResult,
    equals,
    matches,
    Metric,
    OIDCached,
    OIDEnd,
    Result,
    Service,
    SNMPSection,
    SNMPTree,
    State,
    StringTable,
)
from cmk.ccc import debug

Section = Mapping[str, Any]

def _debug(obj, *args, **kwargs) -> None:
    if debug.enabled():
        pprint(obj, *args, **kwargs)

def _int(n: str) -> int:
    try:
        return int(n)
    except ValueError:
        return 0

class CheckState:
    """ Class to track messages and worst state """
    def __init__(self, fallback: str = ""):
        self.state = State.OK
        self.crit = []
        self.warn = []
        self.text = []
        self.fallback = fallback

    def msg(self, sep: str = ", ") -> str:
        """ return current message """
        return sep.join(self.crit + self.warn + self.text)

    def __repr__(self):
        return f"<CheckState state={self.state}, text={self.msg()}>"

    def append(self, text: str):
        """ applies text """
        self.text.append(text)

    def check(self, state: State, text: str):
        """ applies state, text """
        match(state):
            case State.CRIT:
                self.crit.append("CRITICAL: " + text)
            case State.WARN:
                self.warn.append("WARNING: " + text)
            case _:
                self.text.append(text)
        self.state = State.worst(self.state, state)

    def result(self, sep: str = ", ") -> Result:
        """ returns current Result """
        msg = self.msg(sep)
        if not msg:
            msg = self.fallback
        return Result(state=self.state, summary=msg)

def map_vals(vals: list[Union[str, None]], n: str) -> Union[str, None]:
    """ map_vals(['a','b'], "2") """
    i = _int(n)
    try:
        return vals[i-1]
    except IndexError:
        return n

def map_input(n: str) -> str:
    """ map input """
    return map_vals([ 'A', 'B', 'none' ], n)

def map_alarm(n: str) -> Union[str, None]:
    """ map alarm states """
    return map_vals([ None, 'low', 'near-over', 'over' ], n)

def check_alarm(cs: CheckState, s: Mapping[str, Any]):
    """ check alarm """
    k = s.get('alarm')
    if not k:
        return
    state = State.WARN
    if k == 'over':
        state = State.CRIT
    try:
        cs.check(state, {
            'low': "under limit (<{low}{unit})",
            'near-over': "nearly over-loaded (>{near-over}{unit})",
            'over': "over-loaded (>{over}{unit})"
        }[k].format(**s))
    except KeyError:
        cs.check(state, f"alarm {k}")

def map_state(n: str) -> str:
    """ map output state """
    return map_vals([ 'on', 'off' ], n)

def check_outlet_state(cs: CheckState, name: str, k: str):
    """ check outlet state """
    if k == 'on':
        cs.check(State.OK, f"{name} is on")
    elif k == 'off':
        cs.check(State.CRIT, f"{name} is off")
    else:
        cs.check(State.CRIT, f"{name} state {k}")

def map_redundant(n: str) -> str:
    """ map redundancy """
    return map_vals([ 'lost', 'full' ], n)

def check_redundant(cs: CheckState, k: str):
    """ check redundant """
    if k == 'full':
        return
    if k == 'lost':
        cs.check(State.CRIT, "redundancy lost")
    else:
        cs.check(State.CRIT, f"redundancy {k}")

def map_sync(n: str) -> str:
    """ map sync """
    return map_vals([ 'in', 'out' ], n)

def check_sync(cs: CheckState, k: str):
    """ check sync """
    if k == 'in':
        return
    if k == 'out':
        cs.check(State.WARN, "out of sync")
    else:
        cs.check(State.WARN, f"sync {k}")

def map_fault(n: str) -> Union[str, None]:
    """ map fault state """
    return map_vals([ None, 'over', 'under' ], n)

def check_fault(cs: CheckState, item: str, unit: str, k: str, nom: int, r: int):
    """ check fault """
    if not k:
        return
    try:
        low = 'limit'
        hi = 'limit'
        if nom and r:
            low = nom - r
            hi = nom + r
        cs.check(State.WARN, {
            'over': f"{item} above {hi}{unit}",
            'under': f"{item} below {low}{unit}",
        }[k])
    except KeyError:
        cs.check(State.WARN, f"{item} fault {k}")


def check_range(cs: CheckState, item: str, unit: str,
                v: float, low: float, hi: float):
    """ check range """
    if v < low:
        cs.check(State.WARN, f"{item} below {low}{unit}")
    elif v > hi:
        cs.check(State.WARN, f"{item} above {hi}{unit}")

def _modfmt(m: str, n: str) -> str:
    if m != '1':
        return f"{m}-{n}"
    return n

def _mod(i: list[str]) -> str:
    """ [ <mod>, <num> ] -> "(<mod>-)<num>" """
    return _modfmt(i[0], i[1])

def _modt(v: dict) -> str:
    """ { '2': <mod>, '3': <num> } -> "(<mod>-)<num>" """
    return _modfmt(v['2'], v['3'])

def _transpose(tree: StringTable) -> dict:
    """ transpose [["c.#", "v"],...] into { "#": { "c": "v" },... } """
    data={}
    for r in [(i[0].split('.'), i[1]) for i in tree]:
        data.setdefault(r[0][1], {}).update({r[0][0]: r[1]})
    return data

def parse_cyberpower_pdu(
        string_table: Sequence[StringTable]) -> Union[Section, None]:
    """
    0 devices [ [ "<ePDU2IdentEntries>.#", val ]... ]
    1 phase-cfgs [ [ "<ePDU2PhaseConfigEntries>.#", val ]... ]
    2 phases [ [ "<ePDU2PhaseStatusEntries>.#", val ]... ]
    3 switched [ mod, #, name, state ]
    4 metered-cfgs [ mod, #, low, near-over, over ]
    5 metered [ mod, #, name, alarm, amps, power ]
    6 source-cfgs [ "<ePDU2SourceConfigEntry>.#", val ]... ]
    7 sources/inputs [ [ "<ePDU2SourceStatusEntry>.#", val ]... ]
    """

    if not string_table[0]:
        #_debug("No devices found!")
        return None
    _debug("PDU found!")
    #_debug(string_table)
    r = {}

    l = {}
    r['devices'] = l
    for v in _transpose(string_table[0]).values(): # devices
        l[v['2']] = {
            'name': v['3'],
            'fw': v['7'],
            'model': v['9'],
            'serial': v['10'],
        }

    l = {}
    r['phases'] = l
    for v in _transpose(string_table[1]).values(): # phase-cfgs
        l[_modt(v)] = {
            'unit': 'A',
            'low': _int(v['5']),
            'near-over': _int(v['6']),
            'over': _int(v['7']),
            'module': v['2'],
        }

    for v in _transpose(string_table[2]).values(): # phases
        l.setdefault(_modt(v), {}).update({
            'unit': 'A',
            'alarm': map_alarm(v['4']),
            'amps': _int(v['5']) / 10,
            'power': _int(v['7']),
            'module': v['2'],
        })

    l = {}
    r['outlets'] = l
    x = string_table[3] # switched
    y = string_table[4] # metered-cfgs
    z = string_table[5] # metered
    for i in x + y + z:
        l[_mod(i)] = {
            'module': i[0],
            'alarm': None,
        }

    for i in x:
        l[_mod(i)].update({
            'name': i[2],
            'state': map_state(i[3]),
        })

    for i in y:
        l[_mod(i)].update({
            'unit': 'W',
            'low': _int(i[2]),
            'near-over': _int(i[3]),
            'over': _int(i[4]),
        })

    for i in z:
        l[_mod(i)].update({
            'name': i[2],
            'alarm': map_alarm(i[3]),
            'amps': _int(i[4]) / 10,
            'power': _int(i[5]),
        })

    l = {}
    r['sources'] = l

    for n, v in _transpose(string_table[6]).items(): # source-cfgs
        i = _int(v['7'])
        if i == 3:
            j = v['8']
        elif i == 2:
            j = v['9']
        else:
            j = v['10']
        l[n] = {
            'voltage': _int(v['6']),
            'frange': _int(v['4']),
            'vrange': _int(j),
        }

    m = {}
    r['inputs'] = m
    for n, v in _transpose(string_table[7]).items(): # sources/inputs
        l.setdefault(n, {}).update({
            'input': map_input(v['3']),
            'sync': map_sync(v['13']),
            'redundant': map_redundant(v['16']),
            'nfreq': _int(v['4']) / 10,
        })
        m[n+'-A'] = {
            'name': "Source A",
            'voltage': _int(v['5']) / 10,
            'freq': _int(v['7']) / 10,
            'voltageFault': map_fault(v['9']),
            'freqFault': map_fault(v['11']),
        }
        m[n+'-B'] = {
            'name': "Source B",
            'voltage': _int(v['6']) / 10,
            'freq': _int(v['8']) / 10,
            'voltageFault': map_fault(v['10']),
            'freqFault': map_fault(v['12']),
        }

    _debug("PDU parse result:")
    _debug(r)
    return r

snmp_section_cyberpower_pdu_status = SNMPSection(
    name = "cyberpower_pdu_status",
    parse_function = parse_cyberpower_pdu,
    detect = equals(".1.3.6.1.2.1.1.2.0", ".1.3.6.1.4.1.3808.1.1.6"),
    fetch = [
        # ePDU2IdentTable
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.6.2.2", # devices
                 oids = [OIDEnd(), OIDCached("1")]), # ePDU2IdentEntry
        # ePDU2PhaseConfigTable
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.6.4.2", # phase-cfgs
                 oids = [OIDEnd(), OIDCached("1")]), # ePDU2PhaseConfigEntry
        # ePDU2PhaseStatusTable
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.6.4.4", # phases
                 oids = [OIDEnd(), "1"]), # ePDU2PhaseStatusEntry
        # ePDU2OutletSwitchedStatusEntry
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.6.6.1.4.1", # switched
                 oids = [OIDCached("2"), OIDCached("3"), # mod, num
                         OIDCached("4"), "5"]), # name, state
        # ePDU2OutletMeteredConfigEntry
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.6.6.2.2.1", # metered-cfgs
                 oids = [OIDCached("2"), OIDCached("3"), # mod, num
                         OIDCached("5"), OIDCached("6"), # low, near-over
                         OIDCached("7")]), # over
        # ePDU2OutletMeteredStatusEntry
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.6.6.2.4.1", # metered
                 oids = [OIDCached("2"), OIDCached("3"), # mod, num
                         OIDCached("4"), "5", "6", # name, alarm, amps
                         "7"]), # power
        # ePDU2SourceConfigTable
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.6.9.2", # source-cfgs
                 oids = [OIDEnd(), OIDCached("1")]), # ePDU2SourceConfigEntry
        # ePDU2SourceStatusTable
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.6.9.4", # source/inputs
                 oids = [OIDEnd(), "1"]), # ePDU2SourceStatusEntry
    ],
)

def parse_cyberpower_ats(
        string_table: Sequence[StringTable]) -> Union[Section, None]:
    """
    0 device [ [ "<atsIdents>.0", val ]... ]
    1 source [ input, red, sync ]
    2 inputs [ [ "<atsStatusInputEntries>.#", val ]... ]
    3 source-cfg [ voltage, vrange, vnarr, vmed, vwide, frange ]
    4 phases [ [ "<atsLoadStatePhaseEntries>.#", val ]... ]
    5 phase-cfg [ [ "<atsLoadCfgPhaseEntries>.#", val ]... ]
    6 outlets [ #, name, state ]
    """

    if not string_table[0]:
        #_debug("No devices found!")
        return None
    _debug("ATS found!")
    #_debug(string_table)
    r = {}

    l = {}
    r['devices'] = l
    for v in _transpose(string_table[0]).values(): # device
        l['1'] = { # only 0
            'name': v['1'],
            'model': v['2'],
            'fw': v['4'],
            'serial': v['5'],
            'agent': v['10'],
            'afw': v['12'],
            'aserial': v['13'],
        }

    m = {}
    r['sources'] = m
    for i in string_table[1]: # source
        m['1'] = { # only '0'
            'input': map_input(i[0]),
            'redundant': map_redundant(i[1]),
            'sync': map_sync(i[2]),
        }

    l = {}
    r['inputs'] = l
    for n, v in _transpose(string_table[2]).items(): # inputs
        # we need to guess nominal frequency (skip if unknown)
        freq = _int(v['6']) / 10
        if freq > 55:
            nfreq = 60.0
        elif freq > 45:
            nfreq = 50.0
        else:
            nfreq = None
        if nfreq:
            m['1'].update({ 'nfreq': nfreq })

        l['1-' + chr(ord('A')+_int(n)-1)] = {
            'name': v['2'],
            'voltage': _int(v['5']) / 10,
            'freq': freq,
            'voltageFault': map_fault(v['7']),
            'freqFault': map_fault(v['8']),
        }

    for i in string_table[3]: # voltage, vrange, vnarr, vmed, vwide, frange
        j = _int(i[1])
        if j == 3: # narrow
            k = 2
        elif j == 2: # med
            k = 3
        else: # wide
            k = 4
        m['1'].update({ # only '0'
            'voltage': _int(i[0]),
            'frange': _int(i[5]),
            'vrange': _int(k),
        })

    l = {}
    r['phases'] = l
    for n, v in _transpose(string_table[4]).items(): # phases
        l[n] = {
            'unit': 'A',
            'amps': _int(v['3']) / 10,
            'alarm': map_alarm(v['4']),
            'power': _int(v['5']),
            'module': '1',
        }

    for n, v in _transpose(string_table[5]).items(): # phase-cfgs
        l.setdefault(n, {}).update({
            'unit': 'A',
            'low': _int(v['3']),
            'near-over': _int(v['4']),
            'over': _int(v['5']),
        })

    l = {}
    r['outlets'] = l
    for i in string_table[6]: # outlets
        l[i[0]] = {
            'name': i[1],
            'state': map_state(i[2]),
            'alarm': None,
            'module': '1',
        }

    _debug("ATS parse result:")
    _debug(r)
    return r

snmp_section_cyberpower_ats_status = SNMPSection(
    name = "cyberpower_ats_status",
    parse_function = parse_cyberpower_ats,
    parsed_section_name = "cyberpower_pdu_status",
    detect = equals(".1.3.6.1.2.1.1.2.0", ".1.3.6.1.4.1.3808.1.1.5"),
    fetch = [
        # ats
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.5", # device
                 oids = [OIDEnd(), OIDCached("1")]), # atsIdent
        # atsStatusDevice
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.5.2.1", # source
                 oids = ["2.0", "3.0", "4.0"]), # input, redundancy, sync
        # atsStatusInputTable
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.5.2.2.2", # inputs
                 oids = [OIDEnd(), "1"]), # atsStatusInputEntry
        # atsConfig
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.5.3", # source-cfg
                 oids = [OIDCached("2.0"), OIDCached("4.0"), # voltage, vrange
                         OIDCached("5.0"), OIDCached("6.0"), # vnarr, vmed
                         OIDCached("7.0"), OIDCached("8.0")]), # vwide, frange
        # atsLoadStatusPhaseTable
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.5.5.2.2", # phases
                 oids = [OIDEnd(), "1"]), # atsLoadStatusPhaseEntry
        # atsLoadCfgPhaseTable
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.5.5.3.2", # phase-cfgs
                 oids = [OIDEnd(), OIDCached("1")]), # atsLoadCfgPhaseEntry
        # atsOutletStatusEntry
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.5.6.3.1", # outlets
                 oids = [OIDEnd(), OIDCached("2"), "3"]), # name, state
    ],
)

def parse_cyberpower_environ(
        string_table: Sequence[StringTable]) -> Union[Section, None]:
    """
    0 environ [ name, location, tempC, hiC, lowC, humid%, hiH, lowH ]
    """

    if not string_table[0]:
        #_debug("No environs found!")
        return None
    _debug("Environ found!")
    #_debug(string_table)
    r = {}

    l = {}
    r['environs'] = l
    i = string_table[0][0] # environ (only 0)
    if i[2] == '': # no environ available
        return None
    name=i[1]
    if name == '': # fallback to name of location empty
        name=i[0]
    l['0'] = {
        'name': name,
        'temp': _int(i[2]) / 10,
        'hiTemp': _int(i[3]),
        'loTemp': _int(i[4]),
        'hum': _int(i[5]),
        'hiHum': _int(i[6]),
        'loHum': _int(i[7]),
    }

    _debug("Environ parse result:")
    _debug(r)
    return r

snmp_section_cyberpower_environ_status = SNMPSection(
    name = "cyberpower_environ_status",
    parse_function = parse_cyberpower_environ,
    detect = matches(".1.3.6.1.4.1.3808.1.1.4.2.1.0", "[0-9]+"),
    fetch = [
        # environmentSensor
        SNMPTree(base = ".1.3.6.1.4.1.3808.1.1.4", # environ
                 oids = [OIDCached("1.1"), OIDCached("1.2"), # name, loc
                         # C, hiC, lowC
                         "2.6", OIDCached("2.7"), OIDCached("2.8"),
                         # hum, hiHum, lowHum
                         "3.1", OIDCached("3.2"), OIDCached("3.3")]),
    ],
)

def get_section(section: Section, name: str, item: str) -> Union[dict, None]:
    """ return section[name][item] """
    if not section:
        return None
    if name not in section:
        return None
    return section[name].get(item)

def discover_cyberpower_pdu_outlets(section: Section) -> DiscoveryResult:
    """ yield outlet services """
    for i in section['outlets'].keys():
        yield Service(item=i)

def check_cyberpower_pdu_outlets(item: str, section: Section) -> CheckResult:
    """ yield outlet results/metrics """
    s = get_section(section, 'outlets', item)
    if not s:
        return

    cs = CheckState()
    check_outlet_state(cs, s['name'], s['state'])

    if s.get('amps'):
        # limits are in watts
        yield Metric(name = "cps_pdu_outlet_power", value = s['power'],
                     levels = (s['near-over'], s['over']))

        # fetch voltage from source
        v = get_section(section, 'sources', s['module'])
        if v:
            v = v.get('voltage')
        if v:
            yield Metric(name = "cps_pdu_outlet_amps", value = s['amps'],
                         levels = (s['near-over']/v, s['over']/v))
        else:
            yield Metric(name = "cps_pdu_outlet_amps", value = s['amps'])
        cs.append(f"{s['amps']:.1f}A, {s['power']:d}W")

    check_alarm(cs, s)
    yield cs.result()

check_plugin_cyberpower_pdu_outlets = CheckPlugin(
    name = "cyberpower_pdu_outlets",
    sections = [ "cyberpower_pdu_status" ],
    service_name = "Outlet %s",
    discovery_function = discover_cyberpower_pdu_outlets,
    check_function = check_cyberpower_pdu_outlets,
)

def discover_cyberpower_pdu_phases(section: Section) -> DiscoveryResult:
    """ yield phase services """
    for i in section['phases'].keys():
        yield Service(item=i)

def check_cyberpower_pdu_phases(item: str, section: Section) -> CheckResult:
    """ yield phase results/metrics """
    s = get_section(section, 'phases', item)
    if not s:
        return

    cs = CheckState()
    check_alarm(cs, s)

    if s.get('amps') and s.get('power'):
        # limits are in amps, fetch voltage for source
        v = get_section(section, 'sources', s['module'])
        if v:
            v = v.get('voltage')
        if v:
            yield Metric(name = "cps_pdu_phase_power", value = s['power'],
                         levels = (s.get('near-over')*v, s.get('over')*v))
        else:
            yield Metric(name = "cps_pdu_phase_power", value = s['power'])
        yield Metric(name = "cps_pdu_phase_amps", value = s['amps'],
                     levels = (s.get('near-over'), s.get('over')))
        cs.append(f"{s['amps']:.1f}A, {s['power']:d}W")

    yield cs.result()

check_plugin_cyberpower_pdu_phases = CheckPlugin(
    name = "cyberpower_pdu_phases",
    sections = [ "cyberpower_pdu_status" ],
    service_name = "Phase %s",
    discovery_function = discover_cyberpower_pdu_phases,
    check_function = check_cyberpower_pdu_phases,
)

def discover_cyberpower_pdu_sources(section: Section) -> DiscoveryResult:
    """ yield source services """
    for i in section['sources'].keys():
        yield Service(item=i)

def check_cyberpower_pdu_sources(item: str, section: Section) -> CheckResult:
    """ yield source results """
    s = get_section(section, 'sources', item)
    if not s:
        return

    cs = CheckState(f"Source {s['input']} selected, redundant and in-sync")
    check_redundant(cs, s['redundant'])
    check_sync(cs, s['sync'])
    if cs.msg():
        cs.append(f"Source {s['input']} selected")
    yield cs.result()

check_plugin_cyberpower_pdu_sources = CheckPlugin(
    name = "cyberpower_pdu_sources",
    sections = [ "cyberpower_pdu_status" ],
    service_name = "Source %s",
    discovery_function = discover_cyberpower_pdu_sources,
    check_function = check_cyberpower_pdu_sources,
)

def discover_cyberpower_pdu_inputs(section: Section) -> DiscoveryResult:
    """ yield input services """
    for i in section['inputs'].keys():
        yield Service(item=i)

def check_cyberpower_pdu_inputs(item: str, section: Section) -> CheckResult:
    """ yield input results """
    s = get_section(section, 'inputs', item)
    if not s:
        return

    v = 0
    nfreq = None
    lim = item.split('-')[0]
    if lim:
        lim = get_section(section, 'sources', lim)
    if lim:
        v = lim.get('voltage')
    if v != 0:
        yield Metric(name = "cps_pdu_input_voltage", value = s['voltage'],
                     levels = (v - lim['vrange'], v + lim['vrange']))
        if lim:
            nfreq = lim.get('nfreq')
        if nfreq:
            yield Metric(name = "cps_pdu_input_frequency", value = s['freq'],
                         levels = (nfreq - lim['frange'],
                                   nfreq + lim['frange']))
    else:
        yield Metric(name = "cps_pdu_input_voltage", value = s['voltage'])
        yield Metric(name = "cps_pdu_input_frequency", value = s['freq'])

    cs = CheckState()
    if lim:
        check_fault(cs, 'voltage', 'V', s['voltageFault'],
                    v, lim.get('vrange'))
        check_fault(cs, 'frequency', 'Hz', s['freqFault'],
                    nfreq, lim.get('frange'))
    cs.append(f"{s['voltage']:.1f}V, {s['freq']:.1f}Hz")
    yield cs.result()

check_plugin_cyberpower_pdu_inputs = CheckPlugin(
    name = "cyberpower_pdu_inputs",
    sections = [ "cyberpower_pdu_status" ],
    service_name = "Input %s",
    discovery_function = discover_cyberpower_pdu_inputs,
    check_function = check_cyberpower_pdu_inputs,
)

def discover_cyberpower_pdu_devices(section: Section) -> DiscoveryResult:
    """ yield device services """
    for i in section['devices'].keys():
        yield Service(item=i)

def check_cyberpower_pdu_devices(item: str, section: Section) -> CheckResult:
    """ yield device results """
    s = get_section(section, 'devices', item)
    if not s:
        return

    cs = CheckState()
    cs.append(s['name'])
    cs.append(f"{s['model']}: {s['serial']}, fw: {s['fw']}")
    if 'agent' in s:
        cs.append(f"{s['agent']}: {s['aserial']}, fw: {s['afw']}")

    yield cs.result("; ")

check_plugin_cyberpower_pdu_devices = CheckPlugin(
    name = "cyberpower_pdu_devices",
    sections = [ "cyberpower_pdu_status" ],
    service_name = "Device %s",
    discovery_function = discover_cyberpower_pdu_devices,
    check_function = check_cyberpower_pdu_devices,
)

def discover_cyberpower_environ(section: Section) -> DiscoveryResult:
    """ yield environ services """
    for i in section['environs'].keys():
        yield Service(item=i)

def check_cyberpower_environ(item: str, section: Section) -> CheckResult:
    """ yield outlet results/metrics """
    s = get_section(section, 'environs', item)
    if not s:
        return

    cs = CheckState()
    if not s.get('temp'): # in case it's removed
        return

    yield Metric(name = "cps_pdu_environ_temp", value = s['temp'],
                 levels = (s['loTemp'], s['hiTemp']))
    yield Metric(name = "cps_pdu_environ_humidity", value = s['hum'],
                 levels = (s['loHum'], s['hiHum']))
    check_range(cs, "Temp", "C", s['temp'], s['loTemp'], s['hiTemp'])
    check_range(cs, "Humidity", "% RH", s['hum'], s['loHum'], s['hiHum'])

    cs.append(f"{s['name']}: {s['temp']}C, {s['hum']}% RH")
    yield cs.result()

check_plugin_cyberpower_environ = CheckPlugin(
    name = "cyberpower_environ",
    sections = [ "cyberpower_environ_status" ],
    service_name = "Environ %s",
    discovery_function = discover_cyberpower_environ,
    check_function = check_cyberpower_environ,
)
