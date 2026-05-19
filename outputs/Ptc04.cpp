void risky()
{
    try
    {
        std::cout << "run" << std::endl;
    }
    catch(const std::exception& e)
    {
        std::cout << e.what() << std::endl;
    }
}
