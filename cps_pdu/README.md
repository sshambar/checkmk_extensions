# CyberPower PDU/ATS SNMP – Checkmk 2.4 Plugin

A Checkmk 2.4 MKP plugin that monitors **CyberPower ATS/PDUs** via SNMP,
specifically those models that present the sysObjectID OID starting
with .1.3.6.1.4.1.3808.1.1.{5,6}.

Tested against models: PDU44002, PDU44001, RMCARD205, ENVIROSENSOR.
Untested on non-ATS/metered models (best effort based on MIB, feedback
warmly welcomed!)

All limits are pulled from device configuration.  Values that change
infrequently (eg firmware) are cached (updated on periodic discovery checks)

**Requires:** Checkmk 2.4.0+, Python 3.6+, GPLv2 License

---

## Features

- Displays **Device** details such as model, serial number, and firmware
  version.  Creates one service per device.
- Monitors **Outlet** state (on/off), CRIT fires if device is off.  For
  metered outlet devices, also monitors Current (amps) and Power (watts), with
  WARN/CRIT firing if watts below device configured "low" (WARN) or above
  "near-over" (WARN) or "over" (CRIT) thresholds.  Creates one service
  per outlet.  For Metered devices, creates Metric on outlet power (watts)
  and current (amps), and a Perf-O-Meter for outlet power.
- For ATS (Auto Tranfer Switch) devices, monitors **Source**, reporting
  on selected input, and monitoring redundancy (CRIT) and phase sync (WARN).
  Creates one service per source.
- Monitors **Input** Voltages and Frequencies, WARN fires if outside device
  configured thresholds.  Creates one service for input.  Creates Metric on
  input voltage and frequency (HZ).
- Monitors output **Phase** Current (amps) and Power (watts) with
  WARN/CRIT firing if amps below device configured "low" (WARN) or
  above "near-over" (WARN) or "over" (CRIT) thresholds.
  Creates one service per phase.  Create Metric on phase power (watts) and
  current (amps), and Perf-O-Meter for phase power.
- Monitors **Environ** Temperature (C) and Humidity (% RH) (if present).
  WARN fires if above/below device configured limits.  Create Metric
  on temp (C) and humidity (%)

---

## Requirements

| Component | Version |
|---|---|
| Checkmk | 2.4.0+ (CRE/CEE/CME) |
| CyperPower PDU | SNMP enabled (may require network card such as RMCARD205) |

RMCARD firmware 1.6+/PDU firmware 1.3.6+ recommended as it fixes a
SNMP bulk walk bug.  Older versions should disable bulk walk.

---

## Installation

### Via Checkmk GUI (recommended)

1. Go to **Setup → Extension Packages**
2. Click **Upload package** and select `cps_pdu-X.Y.Z.mkp`
3. Enable the package

### Via CLI (as site user)

```bash
mkp add cps_pdu-X.Y.Z.mkp
mkp enable cps_pdu
```

---

## Configuration

### Step 1 – Configure the CyberPower PDU

- Login to PDU web interface

For SNMP v2:
- Navigate to **System/SNMPv1 Service**
- Choose a "Community" name, mark "Access Type" as "Read Only".

For SNMP v3:
- Navigate to **System/SNMPv3 Service**
- Choose a "User Name" (make sure "Enabled" is selected in "Access")
- Set "Authentitation Protocol" to SHA, and choose a password.
- Set "Privacy Protocol" to AES, and choose a password.

### Step 2 – Prepare the PDU Host in Checkmk

Create (or edit) the host representing your CyberPower PDU:

- Set **"Checkmk agent / API integrations"** to
  **"No API integrations, no Checkmk agent"**
- Set **"SNMP"** to **"SNMP v2 or v3"**
- Set **"SNMP credentials"** with credentials entered on the CyberPower
  device.  For SNMPv3 choose "SHA-1 (SHA-96)" and "AES-128" protocols.

### Step 3 – Run Service Discovery

Execute a service discovery on the host. New services should be created
based on the capabilities of the PDU.

### Step 4 – Adjust SNMP Bulk Walk Parameters (optional)

For devices with 10 outlets, making the SNMP bulk walk slightly larger
reduces the number of SNMP packets required for checking the device.

Navigate to **Setup → SNMP rules → Bulk walk: Number of OIDs per bulk**
to override the bulk walk size per host.
Add a rule, and set "Number of OIDs to request per bulk" to
(for 10 outlet device) 12.  Add "Conditions" to match your PDU hosts
(explicit hosts, tags. labels, etc)

### Step 5 – Adjust Check Parameters (optional)

- Login to PDU web interface
- Navigate to **(ATS or PDU)/Manager/Source** to change **Input** Voltage and
  Frequency threasholds.
- Navigate to **(ATS or PDU)/Manager/Device** to change **Phase**
  Current limits.
- For Metered Outlet devices, navigate to **(ATS or PDU)/Manager/Outlet**,
  select an outlet and click "Next".  Change **Outlet** Power thresholds.
- For Environ devices, navigate to **Envir/Configuration**,
  Change **Temperature** and **Humidity** thresholds.

---

## License

GPLv2 — see [LICENSE](../LICENSE)

## Author

Scott Shambarger — [github.com/sshambar](https://github.com/sshambar)
