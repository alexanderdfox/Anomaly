package body Cell_Grid
  with SPARK_Mode => On
is
   function Wrap_X (X : Integer) return X_Range is
      W : constant Integer := Integer (Simulation_Config.Grid_Width);
   begin
      return X_Range (((X - 1 + W) mod W) + 1);
   end Wrap_X;

   function Wrap_Y (Y : Integer) return Y_Range is
      H : constant Integer := Integer (Simulation_Config.Grid_Height);
   begin
      return Y_Range (((Y - 1 + H) mod H) + 1);
   end Wrap_Y;

   function Neighbor_Count (G : Grid; X : X_Range; Y : Y_Range) return Natural is
      Total : Natural := 0;
   begin
      for DY in -1 .. 1 loop
         for DX in -1 .. 1 loop
            if not (DX = 0 and DY = 0) then
               if G (Wrap_Y (Integer (Y) + DY), Wrap_X (Integer (X) + DX)) = Alive then
                  Total := Total + 1;
               end if;
            end if;
         end loop;
      end loop;
      return Total;
   end Neighbor_Count;

   procedure Initialize (G : out Grid) is
   begin
      for Y in Y_Range loop
         for X in X_Range loop
            G (Y, X) := Dead;
         end loop;
      end loop;

      --  Seed pattern = known-good "integrity baseline" memory image.
      G (2, 2) := Alive;
      G (3, 3) := Alive;
      G (4, 1) := Alive;
      G (4, 2) := Alive;
      G (4, 3) := Alive;

      G (8, 10) := Alive;
      G (8, 11) := Alive;
      G (9, 10) := Alive;
      G (9, 11) := Alive;
   end Initialize;

   procedure Evolve_Life (G : in out Grid) is
      Next : Grid := G;
      N    : Natural;
   begin
      for Y in Y_Range loop
         for X in X_Range loop
            N := Neighbor_Count (G, X, Y);
            case G (Y, X) is
               when Alive =>
                  if N < 2 or else N > 3 then
                     Next (Y, X) := Dead;
                  else
                     Next (Y, X) := Alive;
                  end if;
               when Dead =>
                  if N = 3 then
                     Next (Y, X) := Alive;
                  else
                     Next (Y, X) := Dead;
                  end if;
            end case;
         end loop;
      end loop;
      G := Next;
   end Evolve_Life;

   procedure Inject_Anomaly (G : in out Grid; Step : Positive) is
      X : constant X_Range := X_Range (((Step * 3) mod Simulation_Config.Grid_Width) + 1);
      Y : constant Y_Range := Y_Range (((Step * 5) mod Simulation_Config.Grid_Height) + 1);
   begin
      --  Deterministic bit flip simulates memory corruption.
      if G (Y, X) = Alive then
         G (Y, X) := Dead;
      else
         G (Y, X) := Alive;
      end if;
   end Inject_Anomaly;

end Cell_Grid;
