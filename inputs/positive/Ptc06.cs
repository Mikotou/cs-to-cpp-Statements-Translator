// combined object creation, conditionals, list foreach, try-catch, and return
public bool sample(string p1, double p2, YetAnotherClass p3)
{
    SomeClass obj = new SomeClass(p1, p2);
    double number = 10.5;
    try
    {
        double result = obj.do_action(number);
        if(result >= 7 && result % 2 == 0 || number == 12)
        {
            List<string> vec = new List<string>();
            vec.Add("this");
            vec.Add("is");
            vec.Add("complex");
            foreach(var elem in vec)
            {
                Console.WriteLine(elem);
            }
        }
    }
    catch(Exception e)
    {
        Console.WriteLine(e.Message);
    }
    return true;
}
