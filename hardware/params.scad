// Mayo project box — shared parameters, functions, and modules
// All dimensions in millimeters

/* [Box interior dimensions] */
int_w = 150;  // X
int_d = 100;  // Y
int_h = 55;   // Z
wall  = 3;    // wall, floor, and lid thickness

/* [DC barrel jack — back face, centered] */
// Fits standard 5.5mm OD / 2.1mm ID panel-mount jack
barrel_d = 8.5;  // panel hole diameter
barrel_z = 25;   // center height above interior floor

/* [RJ11 jacks — front face, centered pair] */
// Fits standard snap-in 6P4C panel-mount jacks
rj11_cut_w = 14.5;  // cutout width
rj11_cut_h = 10.0;  // cutout height
rj11_z     = 18;    // center height above interior floor
rj11_gap   = 32;    // center-to-center spacing

/* [Raspberry Pi Zero 2W standoffs] */
// PCB: 65 × 30 mm | hole pattern: 58 × 23 mm | M2.5 screws
rpi_hole_x = 58;
rpi_hole_y = 23;
rpi_post_d = 6;    // standoff outer diameter
rpi_post_h = 3;    // standoff height (raises PCB off floor)
rpi_hole_d = 2.7;  // M2.5 clearance hole
rpi_from_x = 15;   // lower-left hole offset from interior front-left corner (X)
rpi_from_y = 15;   // lower-left hole offset from interior front-left corner (Y)

/* [Lid attachment — M3 screws self-tap into corner bosses] */
boss_d  = 8;    // boss outer diameter
boss_h  = 10;   // boss height
screw_d = 3.2;  // M3 clearance hole through lid

$fn = 48;

// ── Derived ──────────────────────────────────────────────────────────────────
ew = int_w + 2 * wall;  // exterior width
ed = int_d + 2 * wall;  // exterior depth
eh = int_h + wall;      // exterior height (floor + walls, open top)

// ── Shared function ───────────────────────────────────────────────────────────
function corner_xy() = [
    [wall  + boss_d/2,         wall  + boss_d/2        ],
    [ew - wall - boss_d/2,     wall  + boss_d/2        ],
    [wall  + boss_d/2,         ed - wall - boss_d/2    ],
    [ew - wall - boss_d/2,     ed - wall - boss_d/2    ]
];

// ── Box shell ────────────────────────────────────────────────────────────────
module box_shell() {
    difference() {
        union() {
            shell_body();
            rpi_posts();
            screw_bosses();
        }
        barrel_cutout();
        rj11_cutouts();
    }
}

module shell_body() {
    difference() {
        cube([ew, ed, eh]);
        // hollow interior — +1 on height ensures clean open top
        translate([wall, wall, wall]) cube([int_w, int_d, int_h + 1]);
    }
}

module screw_bosses() {
    for (p = corner_xy())
        translate([p[0], p[1], eh - boss_h])
            cylinder(d = boss_d, h = boss_h);
}

module rpi_posts() {
    for (p = rpi_hole_offsets())
        translate([wall + rpi_from_x + p[0],
                   wall + rpi_from_y + p[1],
                   wall])
            difference() {
                cylinder(d = rpi_post_d, h = rpi_post_h);
                cylinder(d = rpi_hole_d, h = rpi_post_h + 1);
            }
}

function rpi_hole_offsets() = [
    [0,          0         ],
    [rpi_hole_x, 0         ],
    [0,          rpi_hole_y],
    [rpi_hole_x, rpi_hole_y]
];

module barrel_cutout() {
    // Cylinder points in -Y after rotate([90,0,0]), placed just outside back wall
    translate([ew/2, ed + 1, wall + barrel_z])
        rotate([90, 0, 0])
        cylinder(d = barrel_d, h = wall + 2);
}

module rj11_cutouts() {
    for (offset = [-rj11_gap/2, rj11_gap/2])
        translate([ew/2 + offset - rj11_cut_w/2,
                   -1,
                   wall + rj11_z - rj11_cut_h/2])
            cube([rj11_cut_w, wall + 2, rj11_cut_h]);
}

// ── Lid ──────────────────────────────────────────────────────────────────────
module lid() {
    difference() {
        cube([ew, ed, wall]);
        for (p = corner_xy())
            translate([p[0], p[1], -1])
                cylinder(d = screw_d, h = wall + 2);
    }
}
