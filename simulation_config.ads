package Simulation_Config
  with SPARK_Mode => On
is
   pragma Pure;

   --  Change these constants to tune the simulation quickly.
   Grid_Width       : constant Positive := 20;
   Grid_Height      : constant Positive := 12;
   Ant_Count        : constant Positive := 3;
   Simulation_Steps : constant Positive := 30;
   Corrupt_Every    : constant Positive := 5;
end Simulation_Config;
