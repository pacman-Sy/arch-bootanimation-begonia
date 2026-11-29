SKIPUNZIP=0

ui_print "*******************************"
ui_print "  Arch Boot Animation (begonia)"
ui_print "  1080x2340 @ 60fps"
ui_print "*******************************"

ui_print "- Installing to /system/product/media/bootanimation.zip"
ui_print "- Legacy fallback: /system/media/bootanimation.zip"

set_perm_recursive "$MODPATH" 0 0 0755 0644

ui_print "- Done. Reboot to see the animation."
