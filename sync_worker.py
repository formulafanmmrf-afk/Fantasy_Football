from game_core import sync_real_pl_results

if __name__ == "__main__":
    sync_real_pl_results.clear()
    count, msg = sync_real_pl_results()
    print(msg)
