with Cell_Grid;

package Grid_Renderer
  with SPARK_Mode => Off
is
   procedure Print (G : Cell_Grid.Grid; Title : String);
end Grid_Renderer;
