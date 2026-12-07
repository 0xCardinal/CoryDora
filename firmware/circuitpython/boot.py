"""Keep the normal console and add a separate data port for the configurator."""
import usb_cdc

usb_cdc.enable(console=True, data=True)
