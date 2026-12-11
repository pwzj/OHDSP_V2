"""STM32MP257F GPIO allocation for the OHDSP V10 Streamer.  pin -> (net label, AF signal that must exist or None for plain GPIO)."""
ALLOC = {
    # ---- I2S header H1 (SAI1 + SAI4)
    'PD3': ('SAI1_MCLK_A', 'SAI1_MCLK_A'), 'PD10': ('SAI1_SCK_A', 'SAI1_SCK_A'), 'PD8': ('SAI1_FS_A', 'SAI1_FS_A'),
    'PD9': ('SAI1_SD_A', 'SAI1_SD_A'), 'PD4': ('SAI1_SD_B', 'SAI1_SD_B'),
    'PD1': ('SAI4_SD_A', 'SAI4_SD_A'), 'PB5': ('SAI4_SD_B', 'SAI4_SD_B'),
    'PK2': ('SAI4_SCK_A', 'SAI4_SCK_A'), 'PK4': ('SAI4_FS_A', 'SAI4_FS_A'),
    # ---- H2 (SAI2 + SAI3)
    'PJ13': ('SAI2_MCLK_A', 'SAI2_MCLK_A'), 'PJ11': ('SAI2_SCK_A', 'SAI2_SCK_A'), 'PG2': ('SAI2_FS_A', 'SAI2_FS_A'),
    'PJ12': ('SAI2_SD_A', 'SAI2_SD_A'), 'PA10': ('SAI2_SD_B', 'SAI2_SD_B'),
    'PF7': ('SAI3_SD_A', 'SAI3_SD_A'), 'PC7': ('SAI3_SD_B', 'SAI3_SD_B'),
    'PC8': ('SAI3_SCK_B', 'SAI3_SCK_B'), 'PC4': ('SAI3_FS_B', 'SAI3_FS_B'),
    # ---- H3 (I2S3 master + I2S1 slave)
    'PB11': ('I2S3_MCK', 'I2S3_MCK'), 'PB7': ('I2S3_CK', 'I2S3_CK'), 'PB1': ('I2S3_WS', 'I2S3_WS'),
    'PB8': ('I2S3_SDO', 'I2S3_SDO'), 'PB10': ('I2S3_SDI', 'I2S3_SDI'),
    'PI5': ('I2S1_SDO', 'I2S1_SDO'), 'PF12': ('I2S1_SDI', 'I2S1_SDI'),
    'PD11': ('I2S1_CK', 'I2S1_CK'), 'PD2': ('I2S1_WS', 'I2S1_WS'),
    # ---- audio misc
    'PG14': ('I2S_H1_RSTn', None), 'PG15': ('I2S_H2_RSTn', None), 'PI6': ('I2S_H3_RSTn', None),
    'PF13': ('AUDIOCLK', 'AUDIOCLK'), 'PI10': ('SPDIFRX_IN0', 'SPDIFRX_IN0'), 'PI4': ('MCLK_SEL', None),
    # ---- control headers (Headers sheet)
    'PB0': ('SPI2_SCK', 'SPI2_SCK'), 'PB2': ('SPI2_MOSI', 'SPI2_MOSI'), 'PB6': ('SPI2_MISO', 'SPI2_MISO'), 'PB3': ('SPI2_NSS', 'SPI2_NSS'),
    'PA6': ('SPI4_SCK', 'SPI4_SCK'), 'PA5': ('SPI4_MOSI', 'SPI4_MOSI'), 'PJ15': ('SPI4_MISO', 'SPI4_MISO'), 'PA9': ('SPI4_NSS', 'SPI4_NSS'),
    'PB15': ('SPI5_SCK', 'SPI5_SCK'), 'PG3': ('SPI5_MOSI', 'SPI5_MOSI'), 'PG4': ('SPI5_MISO', 'SPI5_MISO'), 'PC11': ('SPI5_NSS', 'SPI5_NSS'),
    'PB13': ('SPI7_SCK', 'SPI7_SCK'), 'PG11': ('SPI7_MOSI', 'SPI7_MOSI'), 'PA2': ('SPI7_MISO', 'SPI7_MISO'), 'PI1': ('SPI7_NSS', 'SPI7_NSS'),
    'PA3': ('I2C1_SCL', 'I2C1_SCL'), 'PJ10': ('I2C1_SDA', 'I2C1_SDA'),
    'PC12': ('I2C3_SCL', 'I2C3_SCL'), 'PG0': ('I2C3_SDA', 'I2C3_SDA'),
    'PC6': ('I2C4_SCL', 'I2C4_SCL'), 'PA1': ('I2C4_SDA', 'I2C4_SDA'),
    'PH6': ('I2C5_SCL', 'I2C5_SCL'), 'PH2': ('I2C5_SDA', 'I2C5_SDA'),
    'PG5': ('J301_RST', None), 'PG6': ('J302_RST', None), 'PG7': ('J303_RST', None), 'PG8': ('J304_RST', None),
    'PG9': ('J305_RST', None), 'PG10': ('J306_RST', None), 'PG12': ('J307_RST', None), 'PG13': ('J308_RST', None),
    'PI0': ('CTRL_MUTE', None),
    # ---- system (as EV1)
    'PA4': ('USART2_TX', 'USART2_TX'), 'PA8': ('USART2_RX', 'USART2_RX'),
    'PD15': ('I2C7_SCL', 'I2C7_SCL'), 'PD14': ('I2C7_SDA', 'I2C7_SDA'),
    'PA0': ('PMIC_INTn', None), 'PC13': ('WAKEUPn', None),
    # ---- ETH1 RGMII -> RTL8211F (EV1 PCB pad nets)
    'PA13': ('ETH1_TX_CTL', 'ETH1_RGMII_TX_CTL'), 'PC0': ('ETH1_GTX_CLK', 'ETH1_RGMII_GTX_CLK'),
    'PA15': ('ETH1_TXD0', 'ETH1_RGMII_TXD0'), 'PC1': ('ETH1_TXD1', 'ETH1_RGMII_TXD1'),
    'PH10': ('ETH1_TXD2', 'ETH1_RGMII_TXD2'), 'PH11': ('ETH1_TXD3', 'ETH1_RGMII_TXD3'),
    'PA11': ('ETH1_RX_CTL', 'ETH1_RGMII_RX_CTL'), 'PA14': ('ETH1_RX_CLK', 'ETH1_RGMII_RX_CLK'),
    'PF1': ('ETH1_RXD0', 'ETH1_RGMII_RXD0'), 'PC2': ('ETH1_RXD1', 'ETH1_RGMII_RXD1'),
    'PH12': ('ETH1_RXD2', 'ETH1_RGMII_RXD2'), 'PH13': ('ETH1_RXD3', 'ETH1_RGMII_RXD3'),
    'PH9': ('ETH1_CLK125', 'ETH1_RGMII_CLK125'), 'PF3': ('ETH1_CLK', 'ETH1_CLK'),
    'PF0': ('ETH1_MDC', 'ETH1_MDC'), 'PF2': ('ETH1_MDIO', 'ETH1_MDIO'),
    'PA12': ('ETH1_PHY_INTn', 'ETH1_PHY_INTN'), 'PJ9': ('ETH1_PHY_RSTn', None),
    # ---- SDMMC1 microSD, SDMMC2 eMMC (EV1)
    'PE4': ('SDMMC1_D0', 'SDMMC1_D0'), 'PE5': ('SDMMC1_D1', 'SDMMC1_D1'), 'PE0': ('SDMMC1_D2', 'SDMMC1_D2'),
    'PE1': ('SDMMC1_D3', 'SDMMC1_D3'), 'PE2': ('SDMMC1_CMD', 'SDMMC1_CMD'), 'PE3': ('SDMMC1_CK', 'SDMMC1_CK'),
    'PD12': ('SD_DETECTn', None),
    'PE13': ('SDMMC2_D0', 'SDMMC2_D0'), 'PE11': ('SDMMC2_D1', 'SDMMC2_D1'), 'PE8': ('SDMMC2_D2', 'SDMMC2_D2'),
    'PE12': ('SDMMC2_D3', 'SDMMC2_D3'), 'PE10': ('SDMMC2_D4', 'SDMMC2_D4'), 'PE9': ('SDMMC2_D5', 'SDMMC2_D5'),
    'PE6': ('SDMMC2_D6', 'SDMMC2_D6'), 'PE7': ('SDMMC2_D7', 'SDMMC2_D7'), 'PE15': ('SDMMC2_CMD', 'SDMMC2_CMD'),
    'PE14': ('SDMMC2_CK', 'SDMMC2_CK'),
    # ---- USB, LEDs, button
    'PF10': ('USB_VBUS_SENSE', None), 'PJ3': ('USBH_PWR_EN', None), 'PJ4': ('USBH_OCn', None),
    'PJ0': ('LED_STATUS', None), 'PJ1': ('LED_USER', None), 'PJ2': ('USER_BTNn', None),
    # ---- M.2 Key E Wi-Fi/BT: PCIe sideband + BT UART8
    'PA7': ('PCIE_CLKREQn', 'PCIE_CLKREQN'), 'PJ8': ('PCIE_PERSTn', None), 'PH5': ('PCIE_WAKEn', None),
    'PJ14': ('M2_W_DISABLE1n', None), 'PJ5': ('M2_W_DISABLE2n', None),
    'PI11': ('M2_UART_TX', 'UART8_TX'), 'PF11': ('M2_UART_RX', 'UART8_RX'),
    'PF9': ('M2_UART_RTS', 'UART8_RTS'), 'PB12': ('M2_UART_CTS', 'UART8_CTS'),
    'PI8': ('EMMC_RSTn', None),
    # ---- Raspberry Pi 40-pin header (Pi_Header sheet); PCM shares H3 via 0R links
    'PZ3': ('PI_SDA', 'I2C8_SDA'), 'PZ4': ('PI_SCL', 'I2C8_SCL'),
    'PI2': ('PI_ID_SD', None), 'PI3': ('PI_ID_SC', None),
    'PK5': ('PI_TXD', 'USART1_TX'), 'PK7': ('PI_RXD', 'USART1_RX'),
    'PZ7': ('PI_MOSI', 'SPI8_MOSI'), 'PZ8': ('PI_MISO', 'SPI8_MISO'), 'PZ5': ('PI_SCLK', 'SPI8_SCK'),
    'PZ6': ('PI_CE0', 'SPI8_NSS'), 'PZ2': ('PI_CE1', None),
    'PI7': ('PI_PWM0', 'TIM3_CH2'), 'PB9': ('PI_PWM1', 'TIM10_CH1'), 'PF14': ('PI_GPCLK0', 'TIM3_CH4'),
    'PI12': ('PI_GPIO5', None), 'PI13': ('PI_GPIO6', None), 'PI15': ('PI_GPIO16', None), 'PK0': ('PI_GPIO17', None),
    'PH7': ('PI_GPIO22', None), 'PK3': ('PI_GPIO23', None), 'PK6': ('PI_GPIO24', None), 'PJ6': ('PI_GPIO25', None),
    'PJ7': ('PI_GPIO26', None), 'PK1': ('PI_GPIO27', None),
}
