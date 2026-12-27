import { MapPinOff } from 'lucide-react';
import { Link } from 'react-router-dom';
import { PageContainer } from '@/components/common/PageContainer';
import { StateMessage } from '@/components/common/StateMessage';
import { Button } from '@/components/ui/button';
import { usePageTitle } from '@/hooks/usePageTitle';

export default function NotFound() {
  usePageTitle('Page not found');
  return (
    <PageContainer>
      <StateMessage icon={MapPinOff} title="Page not found" text="There is nothing at this address. Check the link or start from the home page.">
        <Button asChild><Link to="/">Go to home page</Link></Button>
      </StateMessage>
    </PageContainer>
  );
}
