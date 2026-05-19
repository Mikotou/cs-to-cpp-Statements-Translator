void current_features(int limit)
{
    int x = 1;
    double y = 2.5;
    bool flag = false;
    x = x + 1;
    if(!(x > limit) || (x + 2) * 3 >= limit)
    {
        std::cout << "ok" << std::endl;
    }
    else
    {
        std::cout << "small" << std::endl;
    }
    std::vector<int> nums;
    nums.push_back(x);
    nums.push_back(2);
    for(int n : nums)
    {
        std::cout << n << std::endl;
    }
}

void main()
{
    current_features(5);
}
