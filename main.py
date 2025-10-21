from core.simulation import Simulation

sim = Simulation()

iron = sim.add_material("Iron Ore", 10)
lathe = sim.add_machine(efficiency=1.2)
press = sim.add_machine(efficiency=0.9)

lathe.input_materials.append(iron)

for _ in range(3):
    sim.run_step()
    print(sim.get_state())
