--  Batch adapter for generated test frames only. Outside the SPARK target.
with Ada.Command_Line;
with Ada.Integer_Text_IO;
with Ada.Text_IO; use Ada.Text_IO;
with Admission; use Admission;

procedure Decide is
   function Digit (C : Character) return Natural is
     (case C is
         when '0' .. '9' => Character'Pos (C) - Character'Pos ('0'),
         when 'a' .. 'f' => Character'Pos (C) - Character'Pos ('a') + 10,
         when others => raise Data_Error);

   function Read_Member return Member is
      F : Member;
      Code : Integer;
   begin
      Ada.Integer_Text_IO.Get (F.Size);
      Ada.Integer_Text_IO.Get (F.Owner);
      Ada.Integer_Text_IO.Get (Code);
      F.Kind := Role'Val (Code);
      declare
         Hex : constant String := Get_Line;
      begin
         if Hex'Length mod 2 = 0 or else Hex (1) /= ' ' then
            raise Data_Error;
         end if;
         F.Name.Last := Hex'Length / 2;
         for I in 1 .. F.Name.Last loop
            F.Name.Data (I) :=
              Character'Val (16 * Digit (Hex (2 * I)) + Digit (Hex (2 * I + 1)));
         end loop;
      end;
      return F;
   end Read_Member;
begin
   while not End_Of_File loop
      declare
         Schema : constant String := Get_Line;
         N      : constant Admission.Count := Admission.Count'Value (Get_Line);
         Links  : constant String (1 .. 4) := Get_Line;
         Graph  : Parents;
         Files  : Inventory;
      begin
         for V in Vertex loop
            Graph (V) := Digit (Links (V));
         end loop;
         for I in 1 .. N loop
            Files (I) := Read_Member;
         end loop;
         Put_Line (Outcome'Image (Admit (Schema, Files, N, Graph)));
      end;
   end loop;
exception
   when others =>
      Ada.Command_Line.Set_Exit_Status (Ada.Command_Line.Failure);
end Decide;
