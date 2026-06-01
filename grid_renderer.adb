with Ada.Text_IO; use Ada.Text_IO;

package body Grid_Renderer is
   procedure Print (G : Cell_Grid.Grid; Title : String) is
   begin
      Put_Line (Title);
      for Y in Cell_Grid.Y_Range loop
         for X in Cell_Grid.X_Range loop
            if G (Y, X) = Cell_Grid.Alive then
               Put ("#");
            else
               Put (".");
            end if;
         end loop;
         New_Line;
      end loop;
   end Print;
end Grid_Renderer;
