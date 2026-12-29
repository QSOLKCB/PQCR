package body Admission with SPARK_Mode is
   function Reserved (P : Path; I : Positive) return Boolean is
      Prefix : String (1 .. 3);
   begin
      if P.Last - I < 2 then
         return False;
      end if;
      Prefix := (Fold (P.Data (I)), Fold (P.Data (I + 1)), Fold (P.Data (I + 2)));
      if P.Last = I + 2 or else P.Data (I + 3) in '.' | '/' then
         return Prefix in "con" | "prn" | "aux" | "nul";
      end if;
      return Prefix in "com" | "lpt" and then P.Data (I + 3) in '1' .. '9'
        and then (P.Last = I + 3 or else P.Data (I + 4) in '.' | '/');
   end Reserved;

   function Total (Files : Inventory; N : Count) return Natural is
      Sum : Natural := 0;
   begin
      for I in 1 .. N loop
         Sum := Sum + Files (I).Size;
         pragma Loop_Invariant (Sum <= I * File_Size'Last);
      end loop;
      return Sum;
   end Total;

   function Occurrences (Files : Inventory; N : Count; K : Role) return Count is
      Found : Count := 0;
   begin
      for I in 1 .. N loop
         if Files (I).Kind = K then
            Found := Found + 1;
         end if;
         pragma Loop_Invariant (Found <= I);
      end loop;
      return Found;
   end Occurrences;

   function Check_Graph (Graph : Parents) return Outcome is
   begin
      for V in Vertex loop
         if Graph (V) = 5 then
            return Missing_Parent;
         end if;
         pragma Loop_Invariant (for all J in Vertex'First .. V => Graph (J) /= 5);
      end loop;
      for V in Vertex loop
         if not Rooted (Graph, V) then
            return Correction_Cycle;
         end if;
         pragma Loop_Invariant (for all J in Vertex'First .. V => Rooted (Graph, J));
      end loop;
      return Model_Pass;
   end Check_Graph;

   function Admit (Schema : String; Files : Inventory; N : Count; Graph : Parents)
                   return Outcome is
   begin
      if Schema /= "pqcr.package.v1" then
         return Unknown_Schema;
      elsif N = 0 or else N > Max_Members then
         return Member_Count;
      end if;
      for I in 1 .. N loop
         if not Portable (Files (I).Name) then
            return Name_Policy;
         end if;
         pragma Loop_Invariant (for all J in 1 .. I => Portable (Files (J).Name));
      end loop;
      if not Unique (Files, N) then
         return Duplicate_Path;
      end if;
      for I in 1 .. N loop
         if Files (I).Size > Max_File then
            return Member_Bytes;
         end if;
         pragma Loop_Invariant (for all J in 1 .. I => Files (J).Size <= Max_File);
      end loop;
      if Total (Files, N) > Max_Total then
         return Total_Bytes;
      elsif not Profiles_Closed (Files, N) then
         return Profile_Link;
      end if;
      for R in Replay loop
         if Occurrences (Files, N, R) /= 1 then
            return History;
         end if;
         pragma Loop_Invariant
           (for all J in Replay'First .. R => Occurrences (Files, N, J) = 1);
      end loop;
      return Check_Graph (Graph);
   end Admit;
end Admission;
