with Ada.Text_IO; use Ada.Text_IO;
with Simulation_Config;
with Cell_Grid;
with Ant_Agents;
with Anomaly_Logger;
with Grid_Renderer;

procedure Main is
   Actual   : Cell_Grid.Grid;
   Expected : Cell_Grid.Grid;
   Ants     : Ant_Agents.Ant_List (1 .. Simulation_Config.Ant_Count);
begin
   Cell_Grid.Initialize (Actual);
   Expected := Actual;
   Ant_Agents.Initialize (Ants);
   Anomaly_Logger.Reset;

   Put_Line ("Security automata simulation starting...");
   Put_Line ("Legend: '#' = live/integrity bit set, '.' = clear bit");
   New_Line;

   for Step in 1 .. Simulation_Config.Simulation_Steps loop
      --  Expected grid models normal system behavior (Life only).
      Cell_Grid.Evolve_Life (Expected);

      --  Real grid evolves too, but may receive corruption events.
      Cell_Grid.Evolve_Life (Actual);
      if Step mod Simulation_Config.Corrupt_Every = 0 then
         Cell_Grid.Inject_Anomaly (Actual, Step);
      end if;

      --  Ant agents perform integrity checks and repair mismatches.
      Ant_Agents.Step
        (Ants          => Ants,
         System_Grid   => Actual,
         Expected_Grid => Expected,
         Tick          => Step);

      Put_Line ("Step" & Integer'Image (Step));
      Grid_Renderer.Print (Actual, "System Grid:");
      New_Line;
   end loop;

   Put_Line ("Simulation complete.");
   Put_Line ("Total anomalies repaired:" & Natural'Image (Anomaly_Logger.Total_Anomalies));
end Main;
