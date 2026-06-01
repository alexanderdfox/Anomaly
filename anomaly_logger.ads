with Cell_Grid;

package Anomaly_Logger
  with SPARK_Mode => Off
is
   procedure Reset;
   procedure Log_Deviation
     (Step        : Positive;
      Ant_Id      : Positive;
      X           : Cell_Grid.X_Range;
      Y           : Cell_Grid.Y_Range;
      Observed    : Cell_Grid.Cell_State;
      Expected    : Cell_Grid.Cell_State);
   function Total_Anomalies return Natural;
end Anomaly_Logger;
