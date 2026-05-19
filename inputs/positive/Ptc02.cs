// List creation, foreach iteration, and Console.WriteLine
public void print_items()
{
    List<string> items = new List<string>();
    items.Add("a");
    items.Add("b");
    foreach(var elem in items)
    {
        Console.WriteLine(elem);
    }
}
