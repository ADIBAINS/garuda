// Schematic view inputs from the prototype CAN and synthetic limit configuration.
export const channelCatalog = {
  "rpm": {
    "unit": "rpm",
    "scale": 0.1,
    "minimum": 0,
    "maximum": 4000
  },
  "throttle": {
    "unit": "1",
    "scale": 0.0001,
    "minimum": 0,
    "maximum": 1
  },
  "load": {
    "unit": "1",
    "scale": 0.0001,
    "minimum": 0,
    "maximum": 1.2
  },
  "cht_1": {
    "unit": "K",
    "scale": 0.01,
    "minimum": 200,
    "maximum": 700
  },
  "egt_1": {
    "unit": "K",
    "scale": 0.01,
    "minimum": 200,
    "maximum": 1400
  },
  "cht_2": {
    "unit": "K",
    "scale": 0.01,
    "minimum": 200,
    "maximum": 700
  },
  "egt_2": {
    "unit": "K",
    "scale": 0.01,
    "minimum": 200,
    "maximum": 1400
  },
  "cht_3": {
    "unit": "K",
    "scale": 0.01,
    "minimum": 200,
    "maximum": 700
  },
  "egt_3": {
    "unit": "K",
    "scale": 0.01,
    "minimum": 200,
    "maximum": 1400
  },
  "cht_4": {
    "unit": "K",
    "scale": 0.01,
    "minimum": 200,
    "maximum": 700
  },
  "egt_4": {
    "unit": "K",
    "scale": 0.01,
    "minimum": 200,
    "maximum": 1400
  },
  "oil_pressure": {
    "unit": "Pa",
    "scale": 10,
    "minimum": 0,
    "maximum": 1000000
  },
  "oil_temperature": {
    "unit": "K",
    "scale": 0.01,
    "minimum": 200,
    "maximum": 700
  },
  "fuel_flow": {
    "unit": "kg/s",
    "scale": 1e-08,
    "minimum": 0,
    "maximum": 0.1
  },
  "vibration_rms": {
    "unit": "m/s²",
    "scale": 0.0001,
    "minimum": 0,
    "maximum": 200
  },
  "vibration_order_1": {
    "unit": "m/s²",
    "scale": 0.0001,
    "minimum": 0,
    "maximum": 200
  },
  "vibration_order_2": {
    "unit": "m/s²",
    "scale": 0.0001,
    "minimum": 0,
    "maximum": 200
  },
  "vibration_broadband": {
    "unit": "m/s²",
    "scale": 0.0001,
    "minimum": 0,
    "maximum": 200
  },
  "vibration_bearing": {
    "unit": "m/s²",
    "scale": 0.0001,
    "minimum": 0,
    "maximum": 200
  },
  "battery_voltage": {
    "unit": "V",
    "scale": 0.001,
    "minimum": 0,
    "maximum": 60
  },
  "alternator_current": {
    "unit": "A",
    "scale": 0.001,
    "minimum": -200,
    "maximum": 300
  },
  "alternator_voltage": {
    "unit": "V",
    "scale": 0.001,
    "minimum": 0,
    "maximum": 60
  },
  "injection_timing_1": {
    "unit": "rad",
    "scale": 1e-06,
    "minimum": -1,
    "maximum": 1
  },
  "injection_pulse_width_1": {
    "unit": "s",
    "scale": 1e-07,
    "minimum": 0,
    "maximum": 0.1
  },
  "injection_timing_2": {
    "unit": "rad",
    "scale": 1e-06,
    "minimum": -1,
    "maximum": 1
  },
  "injection_pulse_width_2": {
    "unit": "s",
    "scale": 1e-07,
    "minimum": 0,
    "maximum": 0.1
  },
  "injection_timing_3": {
    "unit": "rad",
    "scale": 1e-06,
    "minimum": -1,
    "maximum": 1
  },
  "injection_pulse_width_3": {
    "unit": "s",
    "scale": 1e-07,
    "minimum": 0,
    "maximum": 0.1
  },
  "injection_timing_4": {
    "unit": "rad",
    "scale": 1e-06,
    "minimum": -1,
    "maximum": 1
  },
  "injection_pulse_width_4": {
    "unit": "s",
    "scale": 1e-07,
    "minimum": 0,
    "maximum": 0.1
  },
  "altitude": {
    "unit": "m",
    "scale": 0.01,
    "minimum": -500,
    "maximum": 20000
  },
  "ambient_temperature": {
    "unit": "K",
    "scale": 0.01,
    "minimum": 200,
    "maximum": 700
  },
  "ambient_pressure": {
    "unit": "Pa",
    "scale": 1,
    "minimum": 5000,
    "maximum": 120000
  }
} as const;

export const syntheticLimits = {
  "rpm": {
    "pre_high": 2750,
    "hard_high": 3000,
    "unit": "rpm"
  },
  "cht_1": {
    "pre_high": 500,
    "hard_high": 540,
    "unit": "K"
  },
  "cht_2": {
    "pre_high": 500,
    "hard_high": 540,
    "unit": "K"
  },
  "cht_3": {
    "pre_high": 500,
    "hard_high": 540,
    "unit": "K"
  },
  "cht_4": {
    "pre_high": 500,
    "hard_high": 540,
    "unit": "K"
  },
  "egt_1": {
    "pre_high": 1150,
    "hard_high": 1250,
    "unit": "K"
  },
  "egt_2": {
    "pre_high": 1150,
    "hard_high": 1250,
    "unit": "K"
  },
  "egt_3": {
    "pre_high": 1150,
    "hard_high": 1250,
    "unit": "K"
  },
  "egt_4": {
    "pre_high": 1150,
    "hard_high": 1250,
    "unit": "K"
  },
  "oil_pressure": {
    "pre_low": 180000,
    "hard_low": 100000,
    "unit": "Pa"
  },
  "oil_temperature": {
    "pre_high": 410,
    "hard_high": 430,
    "unit": "K"
  },
  "battery_voltage": {
    "pre_low": 11.5,
    "hard_low": 10.5,
    "unit": "V"
  },
  "vibration_rms": {
    "pre_high": 18,
    "hard_high": 30,
    "unit": "m/s²"
  }
} as const;
