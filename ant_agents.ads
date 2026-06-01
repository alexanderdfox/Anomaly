with Cell_Grid;
with Simulation_Config;

package Ant_Agents
  with SPARK_Mode => On
is
   type Direction is (North, East, South, West);

   type Ant is record
      X      : Cell_Grid.X_Range;
      Y      : Cell_Grid.Y_Range;
      Facing : Direction;
   end record;

   type Ant_List is array (Positive range <>) of Ant;

   procedure Initialize (Ants : out Ant_List);
   procedure Step
     (Ants         : in out Ant_List;
      System_Grid  : in out Cell_Grid.Grid;
      Expected_Grid : Cell_Grid.Grid;
      Tick         : Positive)
     with
       Depends => ((Ants, System_Grid) =>+ (Ants, System_Grid, Expected_Grid, Tick));
end Ant_Agents;
