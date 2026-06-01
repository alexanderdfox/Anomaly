with Anomaly_Logger;

package body Ant_Agents
  with SPARK_Mode => Off
is
   type Trail_Grid is array (Cell_Grid.Y_Range, Cell_Grid.X_Range) of Boolean;
   Trail : Trail_Grid := (others => (others => False));

   function Wrap_X (X : Integer) return Cell_Grid.X_Range is
      W : constant Integer := Integer (Simulation_Config.Grid_Width);
   begin
      return Cell_Grid.X_Range (((X - 1 + W) mod W) + 1);
   end Wrap_X;

   function Wrap_Y (Y : Integer) return Cell_Grid.Y_Range is
      H : constant Integer := Integer (Simulation_Config.Grid_Height);
   begin
      return Cell_Grid.Y_Range (((Y - 1 + H) mod H) + 1);
   end Wrap_Y;

   function Turn_Left (D : Direction) return Direction is
   begin
      case D is
         when North => return West;
         when West  => return South;
         when South => return East;
         when East  => return North;
      end case;
   end Turn_Left;

   function Turn_Right (D : Direction) return Direction is
   begin
      case D is
         when North => return East;
         when East  => return South;
         when South => return West;
         when West  => return North;
      end case;
   end Turn_Right;

   procedure Move_Forward (A : in out Ant) is
   begin
      case A.Facing is
         when North =>
            A.Y := Wrap_Y (Integer (A.Y) - 1);
         when South =>
            A.Y := Wrap_Y (Integer (A.Y) + 1);
         when East =>
            A.X := Wrap_X (Integer (A.X) + 1);
         when West =>
            A.X := Wrap_X (Integer (A.X) - 1);
      end case;
   end Move_Forward;

   procedure Initialize (Ants : out Ant_List) is
   begin
      Trail := (others => (others => False));
      for I in Ants'Range loop
         Ants (I).X      := Cell_Grid.X_Range (((I * 4) mod Simulation_Config.Grid_Width) + 1);
         Ants (I).Y      := Cell_Grid.Y_Range (((I * 3) mod Simulation_Config.Grid_Height) + 1);
         Ants (I).Facing := North;
      end loop;
   end Initialize;

   procedure Step
     (Ants         : in out Ant_List;
      System_Grid  : in out Cell_Grid.Grid;
      Expected_Grid : Cell_Grid.Grid;
      Tick         : Positive)
   is
      Observed : Cell_Grid.Cell_State;
      Expected : Cell_Grid.Cell_State;
   begin
      for I in Ants'Range loop
         Observed := System_Grid (Ants (I).Y, Ants (I).X);
         Expected := Expected_Grid (Ants (I).Y, Ants (I).X);

         --  Integrity check: compare current cell to expected cell.
         if Observed /= Expected then
            Anomaly_Logger.Log_Deviation
              (Step     => Tick,
               Ant_Id   => I,
               X        => Ants (I).X,
               Y        => Ants (I).Y,
               Observed => Observed,
               Expected => Expected);
            --  Self-healing: restore to expected state.
            System_Grid (Ants (I).Y, Ants (I).X) := Expected;
         end if;

         --  Langton-like movement on a separate trail layer:
         --  right turn on marked trail, left turn on unmarked trail.
         if Trail (Ants (I).Y, Ants (I).X) then
            Ants (I).Facing := Turn_Right (Ants (I).Facing);
         else
            Ants (I).Facing := Turn_Left (Ants (I).Facing);
         end if;

         Trail (Ants (I).Y, Ants (I).X) := not Trail (Ants (I).Y, Ants (I).X);
         Move_Forward (Ants (I));
      end loop;
   end Step;
end Ant_Agents;
