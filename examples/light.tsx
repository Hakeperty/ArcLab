// arclab: supply VCC 5V 100mA
export default () => (
  <board width="20mm" height="15mm">
    <pinheader name="J1" pinCount={2} pinLabels={["VCC","GND"]} connections={{ VCC: "net.VCC", GND: "net.GND" }} />
    <resistor name="R1" resistance="1k" footprint="0603" connections={{ pin1: "net.VCC", pin2: "net.LIGHT" }} />
    <led name="D1" color="green" footprint="0603" connections={{ anode: "net.LIGHT", cathode: "net.GND" }} />
  </board>
)
