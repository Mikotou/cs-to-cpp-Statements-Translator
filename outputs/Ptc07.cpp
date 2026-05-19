void loops(int limit)
{
    int i = 0;
    while(i < limit)
    {
        for(i = i; i < limit; i = i + 1)
        {
            std::cout << i << std::endl;
        }
    }
}
