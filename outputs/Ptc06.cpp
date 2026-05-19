bool sample(std::string p1, double p2, YetAnotherClass p3)
{
    SomeClass obj(p1, p2);
    double number = 10.5;
    try
    {
        double result = obj.do_action(number);
        if(result >= 7 && result % 2 == 0 || number == 12)
        {
            std::vector<std::string> vec;
            vec.push_back("this");
            vec.push_back("is");
            vec.push_back("complex");
            for(auto elem : vec)
            {
                std::cout << elem << std::endl;
            }
        }
    }
    catch(const std::exception& e)
    {
        std::cout << e.what() << std::endl;
    }
    return true;
}
