with Ada.Text_IO; use Ada.Text_IO;

package body Anomaly_Logger is
   Count : Natural := 0;

   function Image (S : Cell_Grid.Cell_State) return String is
   begin
      case S is
         when Cell_Grid.Alive => return "Alive";
         when Cell_Grid.Dead  => return "Dead";
      end case;
   end Image;

   procedure Reset is
   begin
      Count := 0;
   end Reset;

   procedure Log_Deviation
     (Step        : Positive;
      Ant_Id      : Positive;
      X           : Cell_Grid.X_Range;
      Y           : Cell_Grid.Y_Range;
      Observed    : Cell_Grid.Cell_State;
      Expected    : Cell_Grid.Cell_State)
   is
   begin
      Count := Count + 1;
      Put_Line
        ("[anomaly] step="
         & Positive'Image (Step)
         & " ant="
         & Positive'Image (Ant_Id)
         & " cell=("
         & Integer'Image (Integer (X))
         & ","
         & Integer'Image (Integer (Y))
         & ") observed="
         & Image (Observed)
         & " expected="
         & Image (Expected));
   end Log_Deviation;

   function Total_Anomalies return Natural is
   begin
      return Count;
   end Total_Anomalies;
end Anomaly_Logger;
