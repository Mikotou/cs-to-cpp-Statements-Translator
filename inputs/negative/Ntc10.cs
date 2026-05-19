// foreach over non-collection value
public void bad()
{
    int x = 1;
    foreach(var elem in x)
    {
        Console.WriteLine(elem);
    }
}
