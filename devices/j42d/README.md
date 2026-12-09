# Apple TV HD (4th generation), J42d

Hardware identity, the boot method and the feature states are in
[`device.toml`](device.toml). This file records where the board's data comes
from and what its first boots need to show.

## Sources

- Chip/board: palera1n's DFU table — `IS_APPLE_TV_HD (cpid 0x7000, bdid 0x34)`;
  confirmed by api.ipsw.me (`J42dAP`, platform `t7000`, cpid 28672, bdid 52).
- Product string `AppleTV5,3`: observed on hardware (`palera1n -I`).
- Device tree: `t7000-j42d.dts` in OrchardLinux/linux
  (`compatible = "apple,j42d"`, model "Apple TV HD").
- Unlike the Apple TV 4K (J105a), the Apple TV HD **does** have public restore
  IPSWs; `firmware.json` pins tvOS 26.6.1 (23L781), the newest signed.

## To fill in

- [x] Capture the J42d ADT (`orchard capture-adt`) on a first boot to record the
      wiring below (captured 2026-12-09, 114,688 bytes).
- [ ] Enable PCIe/Wi-Fi, Bluetooth, GPU and USB-EHCI2 Ethernet in `t7000-j42d.dts`
      and add the peripheral firmware outputs (Wi-Fi BCM4350, GPU `gfx-t7000`) to
      `firmware.json`.
- [ ] Visually confirm HDMI output on a display to mark `display = "working"`.

## Wiring (from the captured J42d ADT, 2026-12-09)

| Part | ADT | Linux |
| --- | --- | --- |
| Display | `/arm-io/disp0` (`adbe0,t7000`), `/arm-io/displayport` (`displayport,t7000`) | `simpledrm` boot framebuffer (`fb0`, 1280x720@32bpp) |
| GPU | `/arm-io/sgx` (`gpu,t7000`, PowerVR GX6450) | not enabled in `t7000-j42d.dts` yet |
| Storage | `/arm-io/ans` (`iop,s5l8960x`, `iop-ans-nub`) | `apple-asp` (`asp0n1`, 32 GB, 1 GiB read in 3s) |
| Wi-Fi | `/arm-io/apcie/pci-bridge1/wlan` (`wlan-pcie,bcm4350`), `/arm-io/uart2/wlan` | not enabled in `t7000-j42d.dts` yet |
| Bluetooth | `/arm-io/uart1/bluetooth` (`bluetooth,n88`) | not enabled in `t7000-j42d.dts` yet |
| Ethernet | `/arm-io/usb-complex/usb-ehci2/lan0` | not enabled (no USB host / EHCI driver yet) |
| PMIC | `/arm-io/i2c0/pmu` (`pmu,d2186`) | `rtc-apple-pmic` (`rtc0`) |
| HDMI Audio | `/arm-io/mca0/audio-hoover` (`audio-data,hdmi`) | no HDMI audio driver yet |
| IR / Front LED MCU | `/arm-io/uart0/mcu-bsl0`, `/arm-io/uart3/mcu-comm0` | none |
| Serial console | `/arm-io/uart6/debug-console` (`uart-1,samsung`) | `ttySAC6` (`20a0d8000.serial`) |

## First boot (2026-12-09, tcballard)

RAM-booted `hardware-check` (`7.3.0-rc1-orchard-apple-4k`) over USB-C via
`checkm8-pongo` (`palera1n` route, 15.6 s total):

1. `checkm8-pongo` reached PongoOS → m1n1 → Linux over USB-C with no breakout cable.
2. `usb_serial` (`orchard capture-adt`, 114,688 bytes) and `usb_network`
   (`usb0` at `172.16.42.1/30`, `orchard exec`) worked.
3. `simpledrm` probed `card0`/`fb0` connected at `1280x720` (32 bpp).
4. `storage_read` passed: `asp0n1` (32 GB) fenced read-only, 1 GiB read in 3 s.
5. `dmesg` clean: no IOMMU faults, timeouts, warnings, or oopses.
