M862.3 P "MINI" ; printer model check
M862.1 P0.4 ; nozzle check
M862.6 P"Input shaper"
G90
M83
M104 S215
M140 S60
G28
G29
M104 S215
M109 S215
G92 E0
G1 X0 Y-2 Z0.2 F3000
G1 X60 E9 F1000
G1 X100 E12.5 F1000
G1 E-2 F2100
G1 Z0.4 F720
M73 P30 R1
G1 X50 Y50 F3000
G1 E2 F2100
G1 X80 E2 F1200
G1 Y80 E2
G1 X50 E2
G1 Y50 E2
G1 E-2 F2100
M73 P90 R0
G1 Z30 F720
M104 S0
M140 S0
M107
G1 X178 Y178 F4200
M84 X Y E
M73 P100 R0

; filament used [mm] = 30.0
; filament used [g] = 0.10
; estimated printing time (normal mode) = 1m 10s
; prusaslicer_config = begin
; filament_type = PLA
; nozzle_diameter = 0.4
; printer_model = MINI
; prusaslicer_config = end
