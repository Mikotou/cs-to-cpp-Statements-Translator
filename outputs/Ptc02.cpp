void print_items()
{
    std::vector<std::string> items;
    items.push_back("a");
    items.push_back("b");
    for(auto elem : items)
    {
        std::cout << elem << std::endl;
    }
}
