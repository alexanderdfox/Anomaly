with Simulation_Config;

package Cell_Grid
  with SPARK_Mode => On
is
   subtype X_Range is Positive range 1 .. Simulation_Config.Grid_Width;
   subtype Y_Range is Positive range 1 .. Simulation_Config.Grid_Height;

   type Cell_State is (Dead, Alive);

   type Grid is array (Y_Range, X_Range) of Cell_State;

   procedure Initialize (G : out Grid)
     with
       Post => (for all Y in Y_Range =>
                  (for all X in X_Range =>
                     (if not
                        ((Y = 2 and X = 2)
                         or else (Y = 3 and X = 3)
                         or else (Y = 4 and (X = 1 or else X = 2 or else X = 3))
                         or else (Y = 8 and (X = 10 or else X = 11))
                         or else (Y = 9 and (X = 10 or else X = 11)))
                      then G (Y, X) = Dead)));

   procedure Evolve_Life (G : in out Grid)
     with
       Depends => (G => G);

   procedure Inject_Anomaly (G : in out Grid; Step : Positive)
     with
       Depends => (G =>+ (G, Step));
end Cell_Grid;
