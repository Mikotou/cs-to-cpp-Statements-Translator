// multiple methods, var inference, unary logical not, if-else, and comments
public void current_features(int limit)
{
    // var inference, assignment, unary, parentheses, and typed foreach
    var x = 1;
    var y = 2.5;
    bool flag = false;
    x = x + 1;
    if(!(x > limit) || (x + 2) * 3 >= limit)
    {
        Console.WriteLine("ok");
    }
    else
    {
        Console.WriteLine("small");
    }

    /* block comment should be ignored by the lexer */
    List<int> nums = new List<int>();
    nums.Add(x);
    nums.Add(2);
    foreach(int n in nums)
    {
        Console.WriteLine(n);
    }
}

void main()
{
    current_features(5);
}
