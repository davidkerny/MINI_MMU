// MMU filament sensor for the Original Prusa MINI/MINI+ extruder, see docs/FILAMENT_SENSOR.md
//
// The idler opens when a filament gets between the gears and its tension screw slides 3 mm into the
// extruder. The flag rides on that screw and shades the light gate of the IR board. The bracket holds the
// board on a leaf spring, the calibration screw moves it.
//
// Axes of MINI-extruder-rear.stp: x to the right, y = 0 the Z carriage, y = -31 the motor, z up.
// Both parts lie the way they get printed, no supports. All dimensions in mm.

part  = "all";  // [flag, bracket, all]
gate  = 0;      // where the calibration screw holds the gate, 0 = middle [-1.5:0.1:1.5]
open  = 0;      // how far the filament pushes the flag, 0 = no filament, usually 3 to 3.7

/* measured on the original parts */
ts_y  = -10.75; ts_z = -26;     // axis of the tension screw
seat  = -19;                    // where the spring ends when the original screw is flush with the plastic
hole  = [-17, -20];             // lower mounting screw (x, z)
face  = -31;                    // face with the motor
under = -30;                    // underside of the front part
lip   = -22;                    // left side of the front part under z = -24.5
motor = -32.4;                  // x + z of the motor, with 0.35 clearance

/* IR board: 20.5 x 8 x 1.6, light gate 13.5 and M2 hole 7.5 from the end with the connector */
gx    = -33;                    // middle of the gate
gz    = -27.9;
pcb   = -22.8;                  // face with the parts

/* flag */
x0    = -29.2;                  // under the head of the M3x50
fl    = 1.2;                    // flange
zb    = -28.5;                  // bottom
edge  = gx - 1.5;               // edge of the blade without filament
end   = -43;
stop  = pcb + 2.65;             // the slot of the gate begins 2.4 above the board, the light at 3.1
tip   = stop - .25;             // the blade leans on the end of the groove, so it always reaches the same depth
back  = -16.2;                  // front of the bar

/* bracket */
bot   = -36;                    // the idler goes this low as well
rear  = -17.6;
arm_l = -42.2; arm_r = -37.3;
leaf  = 1.2; leaf_y = -35.9; leaf_l = -40.2; leaf_r = -28.4; leaf_top = -24.5;
hinge = [(leaf_l + leaf_r) / 2, leaf_y + leaf / 2];
reach = pcb + 3.8 - hinge[1];   // hinge to the light
cs_y  = -27.3; cs_z = -33;      // calibration screw
rest  = -2.2;                   // the leaf spring gets printed this far to the left, so it leans on the screw

$fn = 48;

module flag() difference() {
    union() {
        // sleeve between the head of the screw and the spring
        intersection() {
            translate([x0, ts_y, ts_z]) rotate([0, 90, 0]) cylinder(d = 5.6, h = seat - x0);
            translate([x0, ts_y - 5, zb]) cube([seat - x0, 10, 10]);
        }
        translate([x0, back, zb]) cube([fl, ts_y - back, 5.2]);
        // bar in front of the head
        translate([end, back, zb]) cube([x0 + fl - end, 2.2, 3.6]);
        // blade
        translate([end, 0, zb]) linear_extrude(1)
            polygon([[0, back + 1], [0, tip + 1], [1, tip], [edge - end, tip], [edge - end, back + 1]]);
    }
    translate([x0 - 1, ts_y, ts_z]) rotate([0, 90, 0]) cylinder(d = 3.4, h = 20);
}

// what the calibration screw moves, drawn for the gate in the middle
module carrier() difference() {
    union() {
        // arm, its left side a flat roof for the head of the screw
        translate([0, 0, bot]) linear_extrude(leaf_top - bot)
            polygon([[arm_l, leaf_y], [leaf_l, leaf_y], [leaf_l, leaf_y + 2.5], [arm_r, leaf_y + 2.5], [arm_r, rear],
                     [arm_l, rear], [arm_l, cs_y + 4.7], [arm_l - .6, cs_y], [arm_l, cs_y - 4.7]]);
        translate([arm_l, pcb - 1.6, bot]) cube([arm_r - arm_l, rear - pcb + 1.6, 15.6]);
        // frame around the gate, the board leans on its top around the M2 hole, the parts of the board have room under it
        difference() {
            translate([arm_r - .1, pcb, bot]) cube([gx + 4.1 - arm_r + .1, rear - pcb, 15.6]);
            translate([gx, pcb - 1, gz]) translate([-2.4, 0, -2.9]) cube([4.8, 10, 5.8]);
            translate([arm_r, 0, 0]) rotate([90, 0, 90]) linear_extrude(20)
                polygon([[pcb - 1, bot - 1], [pcb + .8, bot - 1], [pcb + .8, gz + 2.5], [pcb, gz + 3.3], [pcb - 1, gz + 3.3]]);
            translate([gx - 2.4, pcb - 1, bot - 1]) cube([4.8, 2.4, 6]);
        }
    }
    // groove for the blade, the slope is there to print without supports
    for (h = [[[arm_l - 1, stop - 1], [gx - 2.4, stop]], [[gx - 2.4, stop], [gx + 5, stop - .8]]]) hull() for (x = h) translate([x[0], 0, gz]) rotate([90, 0, 90])
        linear_extrude(.01) polygon([[x[1], -.7], [x[1], .7], [rear + .1, .7 + (rear - x[1]) * .7], [rear + .1, -.7]]);
    // M2x8 of the board
    translate([gx, pcb - 1, gz + 6]) rotate([-90, 0, 0]) cylinder(d = 1.7, h = 20, $fn = 24);
    // calibration screw
    hull() for (y = [-.8, 1]) translate([arm_l - 2, cs_y + y, cs_z]) rotate([0, 90, 0]) cylinder(d = 3.6, h = 8);
}

module turned(d) translate([hinge[0], hinge[1], 0]) rotate(-asin(d / reach)) translate([-hinge[0], -hinge[1], 0]) children();

module bracket(d = rest) {
    turned(d) carrier();
    translate([leaf_l - 1, leaf_y, bot]) cube([leaf_r - leaf_l + 1.5, leaf, leaf_top - bot]);
    fixed();
}

module fixed() difference() {
    union() {
        // plate under the mounting screw
        translate([0, face, 0]) rotate([90, 0, 0]) linear_extrude(5.2)
            polygon([[leaf_r, bot], [-12, bot], [-12, motor + 12], [-19.9, motor + 19.9], [-25.5, motor + 19.9],
                     [-25.5, leaf_top], [leaf_r, leaf_top]]);
        // corner that keeps it from turning, with the thread of the calibration screw
        translate([lip - 3.7, face - .1, bot]) cube([-12 - lip + 3.7, rear - face + .1, under - .15 - bot]);
        translate([lip - 3.7, face - .1, bot]) cube([3.4, rear - face + .1, 11.1]);
    }
    translate([hole[0], face + 1, hole[1]]) rotate([90, 0, 0]) cylinder(d = 3.4, h = 8);
    translate([lip - 5, cs_y, cs_z]) rotate([0, 90, 0]) cylinder(d = 2.8, h = 20);
    translate([-23.7, face - 8, -16.4]) cube([2, 10, 3]);  // zip tie for the cable
}

/* only for the picture */
module bolt(l) { cylinder(d = 5.5, h = 3); translate([0, 0, 2.9]) cylinder(d = 3, h = l + .1); }
module board() translate([gx - 4, pcb - 1.6, gz - 7]) {
    color("green") cube([8, 1.6, 20.5]);
    color([.15, .15, .15]) translate([2, 1.6, 4.5]) difference() { cube([4, 5.2, 5]); translate([-1, 2.4, 1.55]) cube([6, 4, 1.9]); }
    color([.15, .15, .15]) translate([.2, 1.6 + .25, 17]) cube([7.6, 2.5, 2.5]);
}

if (part == "flag") flag();
else if (part == "bracket") bracket();
else if (part == "carrier") carrier();  // these two only for check.py
else if (part == "fixed") fixed();
else {
    color("gold") translate([open, 0, 0]) flag();
    color("deepskyblue") bracket(gate);
    turned(gate) board();
    color("silver") {
        translate([x0 - 3 + open, ts_y, ts_z]) rotate([0, 90, 0]) bolt(50);
        translate([hole[0], face - 8.2, hole[1]]) rotate([-90, 0, 0]) bolt(40);
        translate([arm_l - 3.6 + gate / 2, cs_y, cs_z]) rotate([0, 90, 0]) bolt(25);
    }
}
