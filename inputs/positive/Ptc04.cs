// try-catch with Exception message output
public void risky()
{
    try
    {
        Console.WriteLine("run");
    }
    catch(Exception e)
    {
        Console.WriteLine(e.Message);
    }
}
