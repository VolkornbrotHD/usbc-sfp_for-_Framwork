"""Pin plan of the DF40 connector between mainboard and daughterboard (MIT). Pin n mates with pin n.

SuperSpeed pairs in one row at the pin 1 end, towards the FPGA, with ground on both sides, so that they never cross; VBUS at the plug end on 8 contacts.
Contact current rating still to be confirmed. The RP2040 sits on the mainboard, so its control signals cross here."""

LINK = {str(i): "GND" for i in range(1, 61)}
LINK.update({"3": "USB_SS_A_RX_P", "5": "USB_SS_A_RX_N", "9": "USB_SS_A_TXC_P", "11": "USB_SS_A_TXC_N",
             "4": "JTAG_TCK", "10": "FLASH_SCK_MCU", "13": "JTAG_TMS", "14": "FLASH_CS_N_MCU",
             "15": "JTAG_TDI", "16": "FLASH_MOSI_MCU", "17": "JTAG_TDO", "18": "FLASH_MISO_MCU",
             "19": "FPGA_RECONFIG_N_MCU", "20": "FPGA_DONE", "21": "FPGA_READY", "22": "FPGA_IRQ_N",
             "23": "FPGA_UART_TX", "24": "FPGA_UART_RX", "25": "USB_LANE_SEL", "26": "LED_STATUS",
             "29": "PWR_EN_AUX", "30": "PWR_EN_CORE", "31": "PWR_EN_SFP", "32": "PWR_PG",
             "33": "SFP_SCL", "34": "SFP_SDA", "35": "SFP_MOD_ABS", "36": "SFP_TX_FAULT", "37": "SFP_RX_LOS",
             "38": "SFP_TX_DISABLE", "39": "SFP_RS0", "40": "SFP_RS1",
             "43": "3V3_VCCIO", "44": "3V3", "45": "3V3_AON", "46": "3V3_AON"})
LINK.update({str(i): "VBUS" for i in range(49, 57)})
LINK["MP"] = "GND"
