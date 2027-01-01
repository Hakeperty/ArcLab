// Renders one tscircuit file without a layout and prints its circuit and what tscircuit itself says about it.
import fs from "node:fs"
import { CircuitRunner } from "@tscircuit/eval"
const say = (x) => { fs.writeSync(1, "\nRESULT " + JSON.stringify(x) + "\n"); process.exit(0) }
process.on("uncaughtException", (e) => say({ crash: String(e?.message ?? e) }))
process.on("unhandledRejection", (e) => say({ crash: String(e?.message ?? e) }))
// About ordering, drawing and names, not about whether the circuit is right.
const beside = /part_not_found|manufacturer|unnamed|schematic|underspecified|^pcb_|^supplier|cad_/
try {
  const r = new CircuitRunner({ platform: { pcbDisabled: true, schematicDisabled: true, partsEngineDisabled: true } })
  await r.executeWithFsMap({ mainComponentPath: "index.tsx", fsMap: { "index.tsx": fs.readFileSync(process.argv[2], "utf8") } })
  await r.renderUntilSettled()
  const all = await r.getCircuitJson()
  const problems = all.filter((e) => /_(error|warning)$/.test(e.type) && !beside.test(e.type)).map((e) => e.message)
  // What the circuit itself does not hold: names of nets, sizes of parts and of the board. Only tools/check_tscircuit.py reads it.
  const more = { nets: all.filter((e) => e.type === "source_net"), size: {}, board: {},
    errors: all.filter((e) => /^source_.*_error$/.test(e.type)).map((e) => ({ type: e.type, message: e.message })) }
  const { circuit } = r._executionContext
  for (const kind of ["resistor", "capacitor", "led"]) for (const e of circuit.selectAll(kind)) more.size[e.name] = e.props.footprint ? String(e.props.footprint) : ""
  for (const e of circuit.selectAll("board")) more.board = { width: String(e.props.width ?? ""), height: String(e.props.height ?? "") }
  say({ problems: [...new Set(problems)], json: all.filter((e) => /^source_(component|port)$/.test(e.type)), more })
} catch (e) { say({ crash: String(e?.message ?? e) }) }
