--  PQCR-205. Pure policy over supplied package facts. No I/O or hashing.
package Admission with SPARK_Mode, Pure is
   Max_Members : constant := 80;
   Max_Name    : constant := 128;
   Max_File    : constant := 262_144;
   Max_Total   : constant := 1_048_576;

   --  One extra value represents an out-of-policy input.
   subtype Count is Natural range 0 .. Max_Members + 1;
   subtype Slot is Positive range 1 .. Max_Members + 1;
   subtype Name_Length is Natural range 0 .. Max_Name + 1;
   subtype File_Size is Natural range 0 .. Max_File + 1;
   type Path is record
      Last : Name_Length := 0;
      Data : String (1 .. Max_Name + 1) := (others => ASCII.NUL);
   end record;

   type Role is (Ordinary, Profile_1, Profile_2, Fixture_1, Fixture_2,
                 R1a, R1b, R2, R3);
   subtype Replay is Role range R1a .. R3;
   type Member is record
      Name  : Path;
      Size  : File_Size := 0;
      Kind  : Role := Ordinary;
      Owner : Count := 0;
   end record;
   type Inventory is array (Slot) of Member;

   --  Parent 0 ends a chain. Parent 5 is an unresolved external identity.
   subtype Node is Natural range 0 .. 5;
   subtype Vertex is Node range 1 .. 4;
   type Parents is array (Vertex) of Node;

   type Outcome is (Unknown_Schema, Member_Count, Name_Policy, Duplicate_Path,
                    Member_Bytes, Total_Bytes, Profile_Link, History,
                    Missing_Parent, Correction_Cycle, Model_Pass);

   function Fold (C : Character) return Character is
     (if C in 'A' .. 'Z' then Character'Val (Character'Pos (C) + 32) else C);

   function Reserved (P : Path; I : Positive) return Boolean
     with Pre => I <= P.Last, Global => null;

   function Allowed (P : Path; I : Positive) return Boolean is
     (P.Data (I) in 'a' .. 'z' | 'A' .. 'Z' | '0' .. '9' | '.' | '-' | '_' | '/'
      and then (if P.Data (I) = '/' then
                  I > 1 and then I < P.Last and then P.Data (I - 1) /= '/')
      and then (if P.Data (I) = '.' then
                  I < P.Last and then P.Data (I + 1) /= '/')
      and then (if I = 1 or else P.Data (I - 1) = '/' then not Reserved (P, I)))
     with Pre => I <= P.Last;

   function Portable (P : Path) return Boolean is
     (P.Last in 1 .. Max_Name and then
        (for all I in 1 .. P.Last => Allowed (P, I)));

   function Same (Left, Right : Path) return Boolean is
     (Left.Last = Right.Last and then
        (for all I in 1 .. Left.Last => Fold (Left.Data (I)) = Fold (Right.Data (I))));

   function Unique (Files : Inventory; N : Count) return Boolean is
     (for all I in 1 .. N =>
        (for all J in 1 .. I - 1 => not Same (Files (I).Name, Files (J).Name)));

   function Total (Files : Inventory; N : Count) return Natural
     with Global => null, Post => Total'Result <= N * File_Size'Last;

   function Occurrences (Files : Inventory; N : Count; K : Role) return Count
     with Global => null, Post => Occurrences'Result <= N;

   function Linked (Files : Inventory; N : Count; F : Member) return Boolean is
     (if F.Kind in Fixture_1 | Fixture_2 then
          F.Owner in 1 .. N and then
            Files (F.Owner).Kind = (if F.Kind = Fixture_1 then Profile_1 else Profile_2)
      else F.Owner = 0);

   function Profiles_Closed (Files : Inventory; N : Count) return Boolean is
     (Occurrences (Files, N, Profile_1) = 1 and then Occurrences (Files, N, Profile_2) = 1
      and then Occurrences (Files, N, Fixture_1) > 0 and then Occurrences (Files, N, Fixture_2) > 0
      and then (for all I in 1 .. N => Linked (Files, N, Files (I))));

   function Step (Graph : Parents; V : Node) return Node is
     (if V in Vertex then Graph (V) else V);

   --  Four vertices suffice. A chain still in the graph has repeated a node.
   function Rooted (Graph : Parents; V : Vertex) return Boolean is
     (Step (Graph, Step (Graph, Step (Graph, Graph (V)))) = 0);

   function Check_Graph (Graph : Parents) return Outcome
     with Global => null,
          Post => Check_Graph'Result =
            (if (for some V in Vertex => Graph (V) = 5) then Missing_Parent
             elsif (for all V in Vertex => Rooted (Graph, V)) then Model_Pass
             else Correction_Cycle);

   function Admit (Schema : String; Files : Inventory; N : Count; Graph : Parents)
                   return Outcome
     with Global => null,
          Post => Admit'Result =
            (if Schema /= "pqcr.package.v1" then Unknown_Schema
             elsif N not in 1 .. Max_Members then Member_Count
             elsif (for some I in 1 .. N => not Portable (Files (I).Name)) then Name_Policy
             elsif not Unique (Files, N) then Duplicate_Path
             elsif (for some I in 1 .. N => Files (I).Size > Max_File) then Member_Bytes
             elsif Total (Files, N) > Max_Total then Total_Bytes
             elsif not Profiles_Closed (Files, N) then Profile_Link
             elsif (for some R in Replay => Occurrences (Files, N, R) /= 1) then History
             else Check_Graph (Graph));
end Admission;
