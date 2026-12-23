// MMU filament sensor for the Original Prusa MINI/MINI+ extruder, see docs/FILAMENT_SENSOR.md
//
// One printed part. It sits in the notch in the lower left corner of the extruder, one M3x12 wedges it there.
// A filament opens the gears and the tension screw of the idler slides about 3 mm into the extruder. The finger leans
// on the head of that screw, follows it and pulls its blade out of the light gate of the IR board.
// The second M3x12 pushes the seat with the board away from the extruder, that is the calibration.
//
// Axes of MINI-extruder-rear.stp: x to the right, y = 0 the Z carriage, y = -31 the motor, z up. Dimensions in mm.
// The part lies the way it gets printed, no supports.

part = "sensor";    // [sensor, finger, seat, frame, wedge screw], only the first one gets printed, the others are for check.py

/* measured on the original extruder */
head  = [-22, -10.75, -26];     // head of the tension screw, flush with the plastic when there is no filament
way   = 3.2;                    // how far a filament of 1.75 mm lets it in
face  = -31;                    // side with the motor
side  = -26.5;                  // left side of the extruder
hole  = [-17, -20];             // hole for the lower mounting screw (x, z) and its radius
hole_r = 3.25;
notch = [[-24.16, -22.13], [-21.95, -24.54]];   // slope in the corner (x, z)

bot   = -28.5;                  // lies on the bed
root  = -50;                    // both springs grow from here

/* finger, drawn in the middle of its way */
fx    = -28.5;
f_end = -24;                    // here the spring ends and the stiff part begins
f_t   = 1;
f_top = -23.3;
bent  = 6;                      // the head bends the finger by this much when there is no filament

/* seat with the IR board: 20.5 x 8 x 1.6, light gate 13.5 and M2 hole 7.5 from the end with the connector */
pcb   = -37.5;                  // side with the parts
gate  = [-18.5, -28];           // middle of the light gate (y, z), its window is 3.1 to 4.3 above the board
sx    = -35.1;
s_end = -28.5;
s_t   = 1.3;
s_top = -16;
screw = [-25.7, -18.6];         // calibration screw (y, z), M3x12
block = [-36.8, -32.3];         // from where to where it has its thread
push  = 1;                      // it bends the spring by this much when cal = 0

$fn = 48;

// A spring bent by a force at the distance a behind its end moves the stiff part as if it turned around a point this far before the end
function pin(l, a) = l * (l / 3 + a / 2) / (l / 2 + a);
f_pin = [fx, f_end - pin(f_end - root, head.y - f_end)];
s_pin = [sx, s_end - pin(s_end - root, screw.x - s_end)];
// open = how deep the tension screw is, cal = how far the calibration screw pushes the seat to the left
function f_angle(open) = asin((way / 2 - open) / (head.y - f_pin.y));
function s_angle(cal) = asin(cal / (screw.x - s_pin.y));

module turned(p, a) translate([p.x, p.y, 0]) rotate(a) translate([-p.x, -p.y, 0]) children();
module slab(top) translate([0, 0, bot]) linear_extrude(top - bot) children();
module along_x(p, d, l) translate(p) rotate([0, 90, 0]) cylinder(d = d, h = l);
module along_y(y0, y1) translate([0, y1, 0]) rotate([90, 0, 0]) linear_extrude(y1 - y0) children();

// spring the way it gets printed, with rounded corners at both ends
module spring(p, end, t, top, a, r) turned(p, a) slab(top) difference() {
    translate([p.x - t / 2 - r, root - .5]) square([t + 2 * r, end - root + .51]);
    for (s = [-1, 1]) hull() for (y = [root + r + .3, end - r]) translate([p.x + s * (t / 2 + r), y]) circle(r);
}

module finger() difference() {
    union() {
        slab(f_top) translate([fx - 1.2, f_end]) square([2.4, head.y + 3 - f_end]);
        // blade
        slab(bot + 1) polygon([[fx, gate.x - 3.2], [pcb + 4.3, gate.x - 1.7], [pcb + 3.7, gate.x - 1.1], [pcb + 3.7, gate.x + 1.1],
                               [pcb + 4.3, gate.x + 1.7], [fx, gate.x + 3.2]]);
        // foot on the head of the tension screw
        along_x([fx, head.y, head.z], 5.4, head.x + way / 2 - fx);
        translate([fx, head.y - 1.6, bot]) cube([head.x + way / 2 - fx, 3.2, head.z - bot]);
    }
    turned(f_pin, -f_angle(0)) along_x([fx - 5, head.y, head.z], 3.3, 20);     // key for the tension screw
    translate([fx - 5, head.y - 5, bot - 1]) cube([20, 10, 1]);
}

module seat() difference() {
    union() {
        slab(-15.6) translate([block.x, s_end]) square([block.y - block.x, 5.5]);
        slab(-21.6) translate([pcb - 6, s_end]) square([block.y - pcb + 6, 5.5]);
        slab(-19.8) translate([pcb - 6, gate.x - 3.5]) square([4.4, 7]);
        slab(-21.6) translate([pcb - 6, s_end]) square([4.4, gate.x + 3.5 - s_end]);
    }
    translate([pcb - 3.1, gate.x - 1.9, bot - 1]) cube([5, 3.8, gate.y + 2.8 - bot + 1]);   // legs of the light gate
    along_x([pcb - 8, gate.x, gate.y + 6], 1.7, 20);     // M2x8 of the board
    along_x([pcb - 8, screw.x, screw.y], 2.8, 20);
}

// The wedge: the screw goes askew. It touches the wall of the hole where it goes in and bites 0.45 into it 6 mm deeper.
function wedge_at(y) = [hole.x, face + y, hole.y] - [cos(32.5), 0, sin(32.5)] * (hole_r - 1.5 + y / 6 * .45);
module wedge(d, h, a, b) hull() for (y = [a, b]) translate(wedge_at(y)) rotate([-90, 0, 0]) cylinder(d = d, h = h);

module frame() {
    difference() {
        along_y(face - 6, face) polygon([[-25, bot], [-14.3, bot], [-14.3, -19], [-15.5, -17.8], [-25, -17.8]]);
        wedge(2.8, .01, -12, 12);
    }
    along_y(face - 1, face + 6) polygon([[-25.2, bot], [notch[1].x - .15, bot], notch[1] + [-.15, .03], notch[0] + [0, -.1], [-25.2, notch[0].y - .1]]);
    slab(s_top) polygon([[-25, face - 5], [-25, root], [sx - 2.2, root], [sx - 2.2, root - 4], [-21.9, root - 4], [-21.9, face - 5]]);
}

// both springs relaxed
module sensor() {
    frame();
    spring(f_pin, f_end, f_t, f_top, f_angle(bent), .7);
    spring(s_pin, s_end, s_t, s_top, s_angle(-push), 1);
    turned(f_pin, f_angle(bent)) finger();
    turned(s_pin, s_angle(-push)) seat();
}

if (part == "sensor") sensor();
else if (part == "finger") finger();
else if (part == "seat") seat();
else if (part == "frame") frame();
else if (part == "wedge screw") { wedge(3, .01, -6, 6); wedge(5.5, 3, -6.01, -6); }

echo(f_pin = f_pin, s_pin = s_pin, pcb = pcb, gate = gate, screw = screw, head = head, way = way, root = root, bot = bot,
     f_end = f_end, f_t = f_t, f_top = f_top, bent = bent, s_end = s_end, s_t = s_t, s_top = s_top, push = push, block = block, side = side, wedge_a = wedge_at(-6), wedge_b = wedge_at(6));
