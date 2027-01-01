# Shift register with eight lights.
board 45x25mm layers=2
supply V5 5V 200mA
ground GND
part J1 header V5 GND DATA CLOCK LATCH
part U1 74hc595
part C1 capacitor 100nF 16V 0603
part R1 resistor 1k 0603
part R2 resistor 1k 0603
part R3 resistor 1k 0603
part R4 resistor 1k 0603
part R5 resistor 1k 0603
part R6 resistor 1k 0603
part R7 resistor 1k 0603
part R8 resistor 1k 0603
part D1 led red 0603
part D2 led red 0603
part D3 led red 0603
part D4 led red 0603
part D5 led red 0603
part D6 led red 0603
part D7 led red 0603
part D8 led red 0603
net V5 J1.V5 U1.VCC U1.SRCLR C1.1
net DATA J1.DATA U1.SER
net CLOCK J1.CLOCK U1.SRCLK
net LATCH J1.LATCH U1.RCLK
net Q1 U1.QA R1.1
net Q2 U1.QB R2.1
net Q3 U1.QC R3.1
net Q4 U1.QD R4.1
net Q5 U1.QE R5.1
net Q6 U1.QF R6.1
net Q7 U1.QG R7.1
net Q8 U1.QH R8.1
net A1 R1.2 D1.A
net A2 R2.2 D2.A
net A3 R3.2 D3.A
net A4 R4.2 D4.A
net A5 R5.2 D5.A
net A6 R6.2 D6.A
net A7 R7.2 D7.A
net A8 R8.2 D8.A
net GND J1.GND U1.GND U1.OE C1.2 D1.K D2.K D3.K D4.K D5.K D6.K D7.K D8.K
nc U1.QH_OUT
