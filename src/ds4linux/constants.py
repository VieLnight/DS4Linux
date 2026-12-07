"""Static tables. Nothing here touches hardware."""

DS4_VENDOR = 0x054C
DS4_PRODUCTS = {
    0x05C4: "DualShock 4",
    0x09CC: "DualShock 4 v2",
    0x0CE6: "DualSense",
}

PROFILE_PASSTHROUGH = "passthrough"
PROFILE_DS4 = "ds4"
PROFILE_X360 = "xbox360"
PROFILE_XONE = "xboxone"
PROFILE_XSERIES = "xboxseries"

PROFILE_LABELS = {
    PROFILE_PASSTHROUGH: "Native passthrough (light bar only, no grab)",
    PROFILE_DS4: "Virtual DualShock 4 (grab + hide physical)",
    PROFILE_X360: "Emulate Xbox 360 pad",
    PROFILE_XONE: "Emulate Xbox One pad",
    PROFILE_XSERIES: "Emulate Xbox Series X|S pad",
}

VIRTUAL_PROFILES = {PROFILE_DS4, PROFILE_X360, PROFILE_XONE, PROFILE_XSERIES}

# logical button names
LOGICAL_BUTTONS = (
    "cross", "circle", "triangle", "square",
    "l1", "r1", "l2", "r2",
    "share", "options", "ps", "l3", "r3",
)

BATTERY_POLL_MIN = 1.0
HOTPLUG_POLL_SEC = 2.0
